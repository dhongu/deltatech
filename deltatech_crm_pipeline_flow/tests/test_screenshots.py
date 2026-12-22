# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Fluxul pipeline-ului CRM”: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Seed-ul șterge (în tranzacția testului) oportunitățile existente și creează 90 de oportunități
# fictive, mutate prin etapele CRM cu un generator aleator cu sămânță fixă, deci ecranele ies la fel
# la fiecare rulare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_crm_pipeline_flow,deltatech_doc_screenshots \
#       --test-tags=/deltatech_crm_pipeline_flow:TestPipelineFlowScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import random
import unittest

from odoo.tests import new_test_user, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Trece „mouse-ul” peste un flux: evenimentul mouseenter, cu coordonatele unui punct din interiorul
# lui, deschide fereastra de detaliu exact ca la un utilizator real.
HOVER_FLOW = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(1500);
    const path = document.querySelector("path[data-key='%s']");
    const box = path.ownerSVGElement.getBoundingClientRect();
    const point = path.getPointAtLength(path.getTotalLength() * 0.3);
    path.dispatchEvent(new MouseEvent("mouseenter", {clientX: box.left + point.x, clientY: box.top + point.y + 12}));
    await sleep(400);
}"""

CLICK_FLOW = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    await sleep(1200);
    document.querySelector("path[data-key='%s']").dispatchEvent(new MouseEvent("click", {bubbles: true}));
    for (let i = 0; i < 40 && !document.querySelector(".o_list_view .o_data_row"); i++) {
        await sleep(250);
    }
}"""

CLICK_VALUE = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    document.querySelector(".o_pipeline_flow_measure_value").click();
    await sleep(1800);
}"""

NAMES = [
    "Implementare ERP",
    "Scanere depozit",
    "Magazin online",
    "Pilot producție",
    "Urmărire flotă",
    "Migrare CRM",
    "Portal B2B",
    "Inventar anual",
]

CONTACTS = ["Ioana Marin", "Andrei Pop", "Elena Stan", "Cristian Dobre", "Maria Vlad", "Bogdan Nistor"]


@tagged("-at_install", "post_install", "fise_screenshots")
class TestPipelineFlowScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_crm_pipeline_flow"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        cls.env = cls.env(context=dict(cls.env.context, mail_notrack=False, tracking_disable=False))
        env = cls.env
        env["crm.lead"].with_context(active_test=False).search([]).unlink()

        cls.ana = new_test_user(env, login="ana_flow", name="Ana Popescu", groups="sales_team.group_sale_salesman")
        cls.mihai = new_test_user(
            env, login="mihai_flow", name="Mihai Ionescu", groups="sales_team.group_sale_salesman"
        )
        cls.radu = new_test_user(env, login="radu_flow", name="Radu Matei", groups="sales_team.group_sale_salesman")
        team = env["crm.team"].search([], limit=1)
        stages = env["crm.stage"].search([("is_won", "=", False)], order="sequence, id")
        won = env["crm.stage"].search([("is_won", "=", True)], order="sequence, id", limit=1)
        cls.stage_first = stages[0]
        cls._seed(stages, won, team)

        main = env.ref("deltatech_crm_pipeline_flow.crm_pipeline_flow_action")
        cls.menu = env.ref("crm.crm_menu_root").id
        cls.action = main.id
        cls.action_agent = cls._copy_action(main, cls.ana)
        cls.action_empty = cls._copy_action(main, cls.radu)

    @classmethod
    def _seed(cls, stages, won, team):
        env = cls.env
        rng = random.Random(7)
        users = cls.ana | cls.mihai
        for i in range(90):
            lead = env["crm.lead"].create(
                {
                    "name": f"{NAMES[i % len(NAMES)]} #{i + 1}",
                    "type": "opportunity",
                    "user_id": users[i % 2].id,
                    "team_id": team.id,
                    "stage_id": stages[0].id,
                    "expected_revenue": rng.choice([1500, 3000, 4500, 8000, 12000, 20000, 35000]),
                    "contact_name": CONTACTS[i % len(CONTACTS)],
                    "email_from": f"contact{i + 1}@exemplu.ro",
                }
            )
            cls._flush()
            idx = 0
            while True:
                r = rng.random()
                if r < 0.16:
                    lead.action_set_lost()
                    break
                if r < 0.30 and idx < len(stages) - 1:
                    break
                if r < 0.36 and idx > 0:
                    idx -= 1
                elif r < 0.44 and idx + 2 < len(stages):
                    idx += 2
                else:
                    idx += 1
                if idx >= len(stages):
                    lead.write({"stage_id": won.id})
                    lead.action_set_won()
                    cls._flush()
                    break
                lead.write({"stage_id": stages[idx].id})
                cls._flush()
        cls._flush()

    @classmethod
    def _flush(cls):
        cls.env.flush_all()
        cls.env.cr.flush()

    def _url(self, action):
        return f"action={action}&menu_id={self.menu}"

    @classmethod
    def _copy_action(cls, main, user):
        """Copy of the menu action filtered on ``user``, keeping its title in every language.

        On 20 ``copy()`` adds " (copy)" to the name, which would show in the breadcrumb.
        """
        action = main.copy(
            {"context": f"{{'search_default_filter_create_date': 1, 'search_default_user_id': {user.id}}}"}
        )
        translations = main.get_field_translations("name")[0]
        action.update_field_translations("name", {t["lang"]: t["value"] or main.name for t in translations})
        return action.id

    def _shots(self):
        lost_key = f"stage_{self.stage_first.id}>lost"
        return [
            {"url": self._url(self.action), "name": "01_flux_pipeline.png", "wait": ".o_pipeline_flow_link"},
            {
                "url": self._url(self.action),
                "name": "02_detaliu_flux.png",
                "wait": ".o_pipeline_flow_link",
                "eval": HOVER_FLOW % lost_key,
            },
            {
                "url": self._url(self.action),
                "name": "03_mod_valoare.png",
                "wait": ".o_pipeline_flow_link",
                "eval": CLICK_VALUE,
                "highlight": ".o_pipeline_flow_measure_value",
            },
            {"url": self._url(self.action_agent), "name": "04_filtru_agent.png", "wait": ".o_pipeline_flow_link"},
            {
                "url": self._url(self.action),
                "name": "05_lista_oportunitati.png",
                "wait": ".o_pipeline_flow_link",
                "eval": CLICK_FLOW % lost_key,
                "eval_wait": 1500,
            },
            {"url": self._url(self.action_empty), "name": "06_fara_rezultate.png", "wait": ".o_view_nocontent"},
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
        # captura bannerului Apps Store, la proporția ferestrei din banner (vezi banner.json)
        self.capture_screenshots(
            [{"url": self._url(self.action), "name": "banner_flow.png", "wait": ".o_pipeline_flow_link"}],
            lang="en_US",
            viewport=(1300, 940),
        )

    def _gif_steps(self):
        lost_flow = f"path[data-key='stage_{self.stage_first.id}>lost']"
        return [
            {"goto": self._url(self.action), "wait": ".o_pipeline_flow_link", "hold": 1500},
            {"caption": "Every opportunity's path, from creation to won or lost", "hold": 2500},
            {"caption": "Here the pipeline leaks: deals lost while still new", "move": lost_flow, "hold": 2500},
            {
                "caption": "Switch to value to weigh the flows by revenue",
                "click": ".o_pipeline_flow_measure_value",
                "hold": 2500,
            },
            {
                "caption": "A click opens the deals behind any flow",
                "click": lost_flow,
                "wait_after": ".o_list_view .o_data_row",
                "hold": 2500,
            },
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
