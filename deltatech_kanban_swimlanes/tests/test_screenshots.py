# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Kanban pe benzi”: în RO pentru fișă și în EN
# (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Modulul depinde doar de `web`; capturile se fac pe pipeline-ul CRM, cel mai cunoscut kanban, deci
# testul rulează doar dacă CRM e instalat. Seed-ul șterge (în tranzacția testului) oportunitățile
# existente și creează 30 de oportunități fictive, împărțite pe trei agenți cu un generator aleator
# cu sămânță fixă, deci ecranele ies la fel la fiecare rulare.
#
# Rulare:
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i crm,deltatech_kanban_swimlanes,deltatech_doc_screenshots \
#       --test-tags=/deltatech_kanban_swimlanes:TestKanbanSwimlanesScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import random
import unittest

from odoo.tests import new_test_user, tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

# Alege câmpul benzilor din butonul Swimlanes, ca un utilizator; %s = cod rulat după aceea.
PICK = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    const until = async (sel) => {
        for (let i = 0; i < 60 && !document.querySelector(sel); i++) {
            await sleep(100);
        }
    };
    await until(".o_swimlane_picker");
    await sleep(600);
    document.querySelector(".o_swimlane_picker").click();
    await until(".o_swimlane_option[data-field='%(field)s']");
    %(then)s
}"""

PICK_LANE = """document.querySelector(".o_swimlane_option[data-field='%(field)s']").click();
    await until(".o_swimlane .o_kanban_record");
    await sleep(900);"""

FOLD_SECOND = """document.querySelectorAll(".o_swimlane_header")[1].click();
    await sleep(900);"""

QUICK_CREATE = """document.querySelector(".o_swimlane .o_kanban_group .o_kanban_quick_add").click();
    await until(".o_swimlane .o_kanban_quick_create");
    await sleep(900);"""

OPEN_GROUP_BY = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 60 && !document.querySelector(".o_swimlane .o_kanban_record"); i++) {
        await sleep(100);
    }
    document.querySelector(".o_searchview_dropdown_toggler").click();
    await sleep(900);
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
    "Etichete raft",
    "Contract service",
]

PARTNERS = [
    "Alfa Distribuție SRL",
    "Beta Construct SRL",
    "Gama Logistic SRL",
    "Delta Mobila SRL",
    "Epsilon Agro SRL",
    "Zeta Retail SRL",
]


@tagged("-at_install", "post_install", "fise_screenshots")
class TestKanbanSwimlanesScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_kanban_swimlanes"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        if "crm.lead" not in cls.env:
            raise unittest.SkipTest("capturile se fac pe pipeline-ul CRM, care nu e instalat")
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env
        env["crm.lead"].with_context(active_test=False).search([]).unlink()
        group = "sales_team.group_sale_salesman"
        cls.users = (
            new_test_user(env, login="ana_lanes", name="Ana Popescu", groups=group)
            | new_test_user(env, login="ioana_lanes", name="Ioana Marin", groups=group)
            | new_test_user(env, login="mihai_lanes", name="Mihai Ionescu", groups=group)
        )
        cls._seed()

        pipeline = env.ref("crm.crm_lead_action_pipeline")
        context = "{'default_type': 'opportunity', 'show_user_team_stages': 1"
        cls.menu = env.ref("crm.crm_menu_root").id
        # in 20 copy() keeps the unique path of the action: the copies get none
        cls.action = pipeline.copy({"name": pipeline.name, "path": False, "context": context + "}"}).id
        cls.action_group_by = pipeline.copy(
            {
                "name": pipeline.name,
                "path": False,
                "context": context + ", 'search_default_salesperson': 1, 'search_default_stage': 2}",
            }
        ).id

    @classmethod
    def _seed(cls):
        env = cls.env
        rng = random.Random(11)
        stages = env["crm.stage"].search([], order="sequence, id")
        team = env["crm.team"].search([], limit=1)
        partners = env["res.partner"].create([{"name": name, "is_company": True} for name in PARTNERS])
        for i in range(30):
            env["crm.lead"].create(
                {
                    "name": f"{NAMES[i % len(NAMES)]} #{i + 1}",
                    "type": "opportunity",
                    "partner_id": partners[i % len(partners)].id,
                    "user_id": cls.users[i % len(cls.users)].id,
                    "team_id": team.id,
                    "stage_id": rng.choice(stages).id,
                    "priority": rng.choice(["0", "0", "1", "2", "3"]),
                    "expected_revenue": rng.choice([1500, 3000, 4500, 8000, 12000, 20000, 35000]),
                }
            )
        env.flush_all()

    def _url(self, action):
        return f"action={action}&menu_id={self.menu}"

    def _shots(self):
        pick = PICK_LANE % {"field": "user_id"}
        return [
            {
                "url": self._url(self.action),
                "name": "01_kanban_standard.png",
                "wait": ".o_kanban_record",
                "highlight": ".o_swimlane_picker",
            },
            {
                "url": self._url(self.action),
                "name": "02_alegere_camp.png",
                "wait": ".o_kanban_record",
                "eval": PICK % {"field": "user_id", "then": "await sleep(500);"},
                "highlight": ".o_swimlane_option[data-field='user_id']",
            },
            {
                "url": self._url(self.action),
                "name": "03_benzi_agent.png",
                "wait": ".o_kanban_record",
                "eval": PICK % {"field": "user_id", "then": pick},
            },
            {
                "url": self._url(self.action),
                "name": "04_banda_pliata.png",
                "wait": ".o_kanban_record",
                "eval": PICK % {"field": "user_id", "then": pick + FOLD_SECOND},
                "highlight": ".o_swimlane_folded .o_swimlane_header",
            },
            {
                "url": self._url(self.action),
                "name": "05_creare_rapida.png",
                "wait": ".o_kanban_record",
                "eval": PICK % {"field": "user_id", "then": pick + QUICK_CREATE},
                "highlight": ".o_swimlane .o_kanban_quick_create",
            },
            {
                "url": self._url(self.action_group_by),
                "name": "06_group_by_standard.png",
                "wait": ".o_swimlane .o_kanban_record",
                "eval": OPEN_GROUP_BY,
                "highlight": ".o_searchview_facet",
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")
        # captura bannerului Apps Store, la proporția ferestrei din banner (vezi banner.json)
        self.capture_screenshots(
            [
                {
                    "url": self._url(self.action),
                    "name": "banner_lanes.png",
                    "wait": ".o_kanban_record",
                    "eval": PICK % {"field": "user_id", "then": PICK_LANE % {"field": "user_id"}},
                }
            ],
            lang="en_US",
            viewport=(1300, 940),
        )

    def _gif_steps(self):
        lane_header = ".o_swimlane:nth-of-type(2) .o_swimlane_header"
        return [
            {"goto": self._url(self.action), "wait": ".o_kanban_record", "hold": 1500},
            {"caption": "The usual pipeline: one column per stage", "hold": 2200},
            {
                "caption": "Add a second axis from the Swimlanes button",
                "click": ".o_swimlane_picker",
                "wait_after": ".o_swimlane_option[data-field='user_id']",
                "hold": 1500,
            },
            {
                "caption": "One lane per salesperson, the stages inside each lane",
                "click": ".o_swimlane_option[data-field='user_id']",
                "wait_after": ".o_swimlane .o_kanban_record",
                "hold": 3000,
            },
            {"caption": "Fold a lane to focus on the others", "click": lane_header, "hold": 2200},
            {"caption": "", "click": lane_header, "hold": 1200},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
