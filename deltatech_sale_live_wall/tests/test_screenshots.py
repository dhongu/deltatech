# © 2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Peretele live de vânzări”: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Modulul depinde de `sale`; meniul Vânzări apare însă doar cu aplicația Vânzări (`sale_management`),
# deci testul rulează doar dacă e instalată. Agenții, clienții și comenzile sunt fictive și create în
# tranzacția testului; fotografiile sunt cele demonstrative din modulul standard `hr`.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> \
#       -i sale_management,deltatech_sale_live_wall,deltatech_doc_screenshots \
#       --test-tags=/deltatech_sale_live_wall:TestLiveWallScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import base64
import unittest
from datetime import datetime, time, timedelta

import pytz

from odoo import fields
from odoo.tests import new_test_user, tagged
from odoo.tools import file_open

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

TZ = "Europe/Bucharest"

# (numele agentului, fotografia demonstrativă din hr)
AGENTS = [
    ("Andrei Dobre", "al"),
    ("Ana Popescu", "mit"),
    ("Ioana Marin", "chs"),
    ("Cristina Pop", "jth"),
    ("Elena Stan", "hne"),
    ("Mihai Ionescu", "stw"),
    ("Vlad Georgescu", "lur"),
    ("Radu Munteanu", "jgo"),
]
# cine vinde (index în AGENTS) și cât, parcurse în buclă: primii apar mai des, deci au totaluri mai mari
SELLERS = [0, 1, 2, 0, 3, 1, 4, 0, 5, 2, 1, 6, 3, 0, 4, 7, 1, 2, 5, 0, 3, 6, 1]
AMOUNTS = [6200, 3450, 9800, 5100, 7650, 2900, 11400, 4300, 8250, 6900, 3700, 12100, 5600]
ORDERS_PER_DAY = [4, 5, 3, 6, 4, 2]
# (partea scursă din ziua de lucru, agentul, valoarea): comenzile de azi, oricând ar rula testul
TODAY = [(0.1, 5, 5850), (0.3, 4, 8680), (0.5, 1, 3120), (0.7, 0, 1800), (0.85, 3, 4950), (0.95, 2, 17300)]

HELPERS = """const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const until = async (sel) => {
        for (let i = 0; i < 80 && !document.querySelector(sel); i++) {
            await sleep(100);
        }
    };
    const confirm = async (id) => {
        await fetch("/web/dataset/call_kw", {
            method: "POST",
            headers: {"Content-Type": "application/json"},
            body: JSON.stringify({
                jsonrpc: "2.0",
                method: "call",
                params: {model: "sale.order", method: "action_confirm", args: [[id]], kwargs: {}},
            }),
        });
        // în tranzacția testului semnalul live nu se livrează: revenirea în pagină citește și ea cifrele
        document.dispatchEvent(new Event("visibilitychange"));
    };"""


def script(body):
    return "async () => {\n    " + HELPERS + "\n    " + body + "\n}"


SETTLED = script("await sleep(2300);")
SHOW_TODAY = script(
    """document.querySelector("button[data-period=today]").click();
    await until(".o_live_wall_periods button[data-period=today][aria-pressed=true]");
    await sleep(2500);
    // revenirea la lună, pentru capturile următoare
    localStorage.setItem("live_wall.period", "month");"""
)


@tagged("-at_install", "post_install", "fise_screenshots")
class TestLiveWallScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_sale_live_wall"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if not cls.env["ir.module.module"]._get("sale_management").state == "installed":
            raise unittest.SkipTest("capturile cer aplicația Vânzări instalată")
        cls.company = cls.prepare_ro_company(name="Demo Distribuție SRL")
        cls._seed()

    @classmethod
    def _seed(cls):
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.tz = TZ
        admin.group_ids = [
            (4, env.ref("sales_team.group_sale_manager").id),
            (4, env.ref("base.group_system").id),
        ]
        env["product.pricelist"].search([]).currency_id = cls.company.currency_id
        # cota standard din România; baza fără plan de conturi RO vine cu 15%
        tax = cls.company.account_sale_tax_id
        if tax and tax.amount != 21:
            tax.amount = 21
            for lang, label in (("en_US", "VAT 21%"), ("ro_RO", "TVA 21%")):
                tax.with_context(lang=lang).name = "21%"
                tax.tax_group_id.with_context(lang=lang).name = label
        # comenzile demonstrative ale bazei nu au ce căuta în perioada capturilor
        env["sale.order"].search([("company_id", "=", cls.company.id)]).date_order = datetime(2020, 1, 1)
        cls.users = env["res.users"]
        for index, (name, photo) in enumerate(AGENTS):
            user = new_test_user(
                env,
                login=f"live_wall_agent_{index}",
                name=name,
                groups="sales_team.group_sale_salesman",
                company_id=cls.company.id,
                company_ids=[(6, 0, cls.company.ids)],
            )
            with file_open(f"hr/static/img/employee_{photo}-image.jpg", "rb") as image:
                user.image_1920 = base64.b64encode(image.read())
            cls.users += user
        cls.partner = env["res.partner"].create({"name": "Alfa Logistic SRL", "is_company": True})
        cls.product = env["product.product"].create({"name": "Raft metalic 2 m", "type": "consu"})

        now = datetime.now(pytz.timezone(TZ)).replace(tzinfo=None)
        midnight = datetime.combine(now.date(), time.min)
        first = midnight.replace(day=1)
        previous = (first - timedelta(days=1)).replace(day=1)
        step = 0
        day = previous
        while day < midnight:
            if day == first:
                step = 0  # luna curentă reia ciclul, cu valori ceva mai mari
            if day.weekday() < 6:
                for slot in range(ORDERS_PER_DAY[day.toordinal() % len(ORDERS_PER_DAY)]):
                    amount = AMOUNTS[step % len(AMOUNTS)] * (1.12 if day >= first else 1)
                    seller = cls.users[SELLERS[step % len(SELLERS)]]
                    cls._order(seller, amount, day + timedelta(hours=9 + slot))
                    step += 1
            day += timedelta(days=1)
        opening = midnight + timedelta(hours=8) if now.hour >= 9 else midnight
        for part, agent, amount in TODAY:
            cls._order(cls.users[agent], amount, opening + (now - opening) * part)
        env.flush_all()

        figures = env["sale.order"].with_user(admin).with_company(cls.company).get_live_wall_data("month")
        cls.company.live_wall_monthly_target = round(figures["total"] / 0.82, -5) or 100000
        # prima comandă o confirmă liderul; a doua urcă agentul de pe locul 4 pe locul 3
        leaders = figures["leaders"]
        cls.of_leader = cls._order(env["res.users"].browse(leaders[0]["id"]), 18300)
        climb = leaders[2]["amount"] - leaders[3]["amount"]
        cls.of_climber = cls._order(env["res.users"].browse(leaders[3]["id"]), round(climb + 2600, -2))
        cls.action = env.ref("deltatech_sale_live_wall.action_live_wall")
        cls.orders = env.ref("sale.action_orders")
        cls.settings = env.ref("sale.action_sale_config_settings")
        cls.menu = env.ref("sale.sale_menu_root")
        env.flush_all()

    @classmethod
    def _order(cls, user, amount, local=None):
        """O comandă confirmată la ora locală dată, sau o ofertă de confirmat din browser."""
        order = cls.env["sale.order"].create(
            {
                "partner_id": cls.partner.id,
                "company_id": cls.company.id,
                "user_id": user.id,
                "order_line": [(0, 0, {"product_id": cls.product.id, "price_unit": round(amount, -1)})],
            }
        )
        if local:
            utc = pytz.timezone(TZ).localize(local).astimezone(pytz.utc)
            order.write({"state": "sale", "date_order": fields.Datetime.to_string(utc)})
        return order

    def _shots(self):
        wall = {"url": f"action={self.action.id}", "wait": ".o_live_wall_leader", "trim": False}
        return [
            {
                "name": "01_tinta_lunara.png",
                "url": f"action={self.settings.id}&menu_id={self.menu.id}",
                "wait": "#live_wall_monthly_target",
                "timeout": 40000,
                "eval": script(
                    "document.querySelector('#live_wall_monthly_target').scrollIntoView({block: 'center'});"
                ),
                "highlight": "#live_wall_monthly_target",
            },
            {
                "name": "02_meniu_perete_live.png",
                "url": f"action={self.orders.id}&menu_id={self.menu.id}",
                "click_btn": "[data-menu-xmlid='sale.sale_order_menu']",
                "wait_after": "[data-menu-xmlid='deltatech_sale_live_wall.menu_live_wall']",
                "highlight": "[data-menu-xmlid='deltatech_sale_live_wall.menu_live_wall']",
            },
            {**wall, "name": "03_perete_luna.png", "eval": SETTLED},
            {**wall, "name": "04_perioada_astazi.png", "eval": SHOW_TODAY, "highlight": ".o_live_wall_controls"},
            {
                **wall,
                "name": "05_vanzare_noua.png",
                "eval": script(
                    f"""await sleep(500);
                    confirm({self.of_leader.id});
                    await until(".o_live_wall_celebration");
                    await sleep(300);"""
                ),
                "eval_wait": 100,
                "settle": 1100,
            },
            {
                **wall,
                "name": "06_clasament_actualizat.png",
                "eval": script(
                    f"""await sleep(500);
                    confirm({self.of_climber.id});
                    await until(".o_live_wall_celebration");
                    document.querySelector(".o_live_wall_celebration").click();
                    await sleep(2500);"""
                ),
                "highlight": ".o_live_wall_leader[data-rank='3']",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots(), viewport=(1600, 900))

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US", viewport=(1600, 900))

    def test_capture_banner(self):
        """Captura bannerului Apps Store, la proporția ferestrei din banner (vezi banner.json)."""
        self.capture_screenshots(
            [
                {
                    "url": f"action={self.action.id}",
                    "name": "banner_wall.png",
                    "wait": ".o_live_wall_leader",
                    "trim": False,
                    "eval": SETTLED,
                }
            ],
            lang="en_US",
            viewport=(1250, 900),
        )

    def _gif_steps(self):
        def order(record):
            # cu întârziere: pasul se termină înainte, ca să prindem celebrarea de la primul cadru
            return script(f"setTimeout(() => confirm({record.id}), 2600);")

        def film(frames, ms):
            # înregistratorul face câte un cadru pe pas: animațiile cer mai mulți pași scurți
            return [{"hold": ms} for _frame in range(frames)]

        close = script("document.querySelector('.o_live_wall_celebration').click();")
        return [
            {"goto": f"action={self.action.id}", "wait": ".o_live_wall_leader", "eval": SETTLED, "hold": 1200},
            {"caption": "The TV in the sales office shows how the month is going", "hold": 3000},
            {"caption": "Somebody confirms an order, anywhere in Odoo", "hold": 1800, "eval": order(self.of_leader)},
            {"caption": "", "wait": ".o_live_wall_celebration", "hold": 90},
            *film(15, 200),
            {"hold": 900},
            {"eval": close, "hold": 200},
            {"caption": "The next sale changes the leaderboard", "hold": 1800, "eval": order(self.of_climber)},
            {"caption": "", "wait": ".o_live_wall_celebration", "hold": 90},
            *film(9, 200),
            {"wait": ".o_live_wall:not(:has(.o_live_wall_celebration))", "hold": 100},
            *film(8, 130),
            {"caption": "Rows slide to their new places, figures count up", "hold": 3000},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        # fond închis și confetti: 64 de culori ajung și țin fișierul la o mărime rezonabilă
        self.capture_gif(self._gif_steps(), lang="en_US", scale=0.75, colors=64)
