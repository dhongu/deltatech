# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
"""Capturile fișei consultant (RO) și ale readme/USAGE.md (EN), plus GIF-ul demo.

GitHub este simulat (``FakeGithub``): seed-ul rulează sincronizarea reală a modulului pe
repository-ul din memorie, deci ecranele arată exact ce scrie sincronizarea.

Rulare:

    ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_business_process_github,deltatech_doc_screenshots \
        --test-tags=/deltatech_business_process_github:TestBusinessProcessGithubScreenshots \
        --stop-after-init --http-port=8197 --gevent-port=8198
"""

import re
import unittest

from odoo.tests import tagged

from .fake_github import FakeGithub

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MODULE = "deltatech_business_process_github"
REPO = "terrabit/client-implementare"

PROCESSES = [
    {
        "code": "BP-SAL-01",
        "name": "Order to cash",
        "area": "Sales",
        "description": "<p>From the quotation to the customer payment.</p>",
        "steps": [
            {"code": "ST-SAL-1", "name": "Create quotation", "sequence": 10},
            {"code": "ST-SAL-2", "name": "Confirm order", "sequence": 20},
            {"code": "ST-SAL-3", "name": "Invoice the order", "sequence": 30},
        ],
    },
    {
        "code": "BP-PUR-01",
        "name": "Procure to pay",
        "area": "Purchase",
        "description": "<p>From the request for quotation to the vendor payment.</p>",
        "steps": [
            {"code": "ST-PUR-1", "name": "Request for quotation", "sequence": 10},
            {"code": "ST-PUR-2", "name": "Receive products", "sequence": 20},
        ],
    },
]


@tagged("-at_install", "post_install", "fise_screenshots")
class TestBusinessProcessGithubScreenshots(ScreenshotCase or object):
    screenshots_module = MODULE

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="RO Company")
        env = cls.env
        admin = env.ref("base.user_admin")
        admin.write(
            {
                "group_ids": [
                    (4, env.ref("deltatech_business_process.group_business_process_manager").id),
                    (4, env.ref("deltatech_business_process.group_business_process_responsible").id),
                ]
            }
        )
        cls.tester = env["res.partner"].create({"name": "Ana Tester"})
        cls.consultant = env["res.partner"].create({"name": "Ion Consultant"})
        cls.github = FakeGithub(repo=REPO)
        for process in PROCESSES:
            cls.github.put_json(f"processes/{process['code']}/process.json", process)
        with cls.github.patched():
            cls._seed_customer()
        cls.github_pub = FakeGithub(repo="terrabit/client-implementare-terrabit")
        with cls.github_pub.patched():
            cls._seed_terrabit()
        env.flush_all()

    # ------------------------------------------------------------------ seed
    @classmethod
    def _project(cls, name, code, role, connect=True):
        project = cls.env["business.project"].create(
            {
                "name": name,
                "code": code,
                "customer_id": cls.env.company.partner_id.id,
                "github_repo": REPO,
                "github_token": "github_pat_11ABCDEFG0123456789",
                "github_role": role,
            }
        )
        if connect:
            project.action_github_connect()
        return project

    @classmethod
    def _seed_customer(cls):
        env = cls.env
        cls.project_new = cls._project("Implementare Odoo - etapa 2", "IMPL2", "subscriber", connect=False)
        cls.project_error = cls._project("Implementare Odoo - test", "IMPLT", "subscriber", connect=False)
        cls.project_error.github_repo = "terrabit/client-implementare-vechi"
        cls.github.not_found = True
        cls.project_error.with_context(lang="ro_RO").action_github_connect()
        cls.github.not_found = False

        cls.project = cls._project("Implementare Odoo", "IMPL", "subscriber")
        cls.project.action_github_sync()
        cls.process = env["business.process"].search([("project_id", "=", cls.project.id), ("code", "=", "BP-SAL-01")])
        cls.action_processes = env["ir.actions.act_window"].create(
            {
                "name": "Procese",
                "res_model": "business.process",
                "view_mode": "list,form",
                "domain": [("project_id", "=", cls.project.id)],
            }
        )

        # testul UAT în lucru
        cls.test_run = cls._uat_test("UAT runda 2")
        cls.test_run.action_run()
        steps = cls.test_run.test_step_ids.sorted(lambda s: s.step_id.sequence)
        steps[0].write({"result": "failed", "observation": "Price list ignored"})
        steps[1].write({"result": "passed"})

        # testul UAT închis, scris în repository
        cls.test_done = cls._uat_test("UAT runda 1")
        cls.test_done.action_run()
        cls.test_done.test_step_ids.sorted(lambda s: s.step_id.sequence)[0].write(
            {"result": "failed", "observation": "Price list ignored"}
        )
        cls.test_done.action_done()

        failed_step = cls.test_done.test_step_ids.filtered(lambda s: s.result == "failed")[:1]
        Issue = env["business.issue"]
        values = {
            "project_id": cls.project.id,
            "process_id": cls.process.id,
            "area_id": cls.process.area_id.id,
            "raise_by_id": cls.tester.id,
            "severity": "major",
            "category": "defect",
        }

        # problema trimisă
        cls.issue_sent = Issue.create(
            dict(values, name="Wrong price on the sales order", description="The customer price list is ignored.")
        )
        cls.issue_sent.button_send()

        # problema cu discuția și starea Rezolvat, venită din GitHub
        cls.issue_talk = Issue.create(
            dict(
                values,
                name="Discount not printed on the quotation",
                description="The discount column is missing on the PDF.",
                step_test_id=failed_step.id,
            )
        )
        cls.issue_talk.button_send()
        cls.issue_talk.with_user(env.ref("base.user_admin")).message_post(
            body="Still wrong after the update.", message_type="comment", subtype_xmlid="mail.mt_comment"
        )
        number = cls.issue_talk.github_number
        cls.github.add_comment(
            number,
            "Fixed in the quotation report. Please retest.\n\n<!-- bp-meta -->\n---\n_Written by Ion Consultant in Odoo._",
        )
        labels = [label["name"] for label in cls.github.issues[number]["labels"] if "state:" not in label["name"]]
        cls.github.edit_issue(number, labels=[*labels, "bp:state:solved"])

        # chatter-ul de captură: doar discuția, fără mesajele automate ale modulului de bază
        cls.project.action_github_sync()
        cls.issue_talk.message_ids.filtered(lambda m: m.message_type != "comment").sudo().unlink()

        # problema închisă
        cls.issue_closed = Issue.create(
            dict(values, name="Wrong unit of measure on the delivery", description="Pieces instead of boxes.")
        )
        cls.issue_closed.button_send()
        cls.github.edit_issue(cls.issue_closed.github_number, labels=["bp:state:in_test"])
        cls.project.action_github_sync()
        cls.issue_closed.write({"closed_date": "2026-12-22"})
        cls.issue_closed.with_user(env.ref("base.user_admin")).button_done()

        # problema trimisă cu GitHub indisponibil: rămâne în coada de trimitere
        cls.github.down = True
        cls.issue_pending = Issue.create(
            dict(values, name="Invoice without the payment term", description="The payment term is empty.")
        )
        cls.issue_pending.button_send()
        cls.github.down = False

    @classmethod
    def _uat_test(cls, name):
        test = cls.env["business.process.test"].create(
            {"name": name, "process_id": cls.process.id, "scope": "user_acceptance", "tester_id": cls.tester.id}
        )
        for step in cls.process.step_ids:
            cls.env["business.process.step.test"].create(
                {"process_test_id": test.id, "step_id": step.id, "process_id": cls.process.id}
            )
        return test

    @classmethod
    def _seed_terrabit(cls):
        """Proiectul Terrabit (Publisher) în aceeași bază, pe un repository propriu."""
        env = cls.env
        customer_files = {path: content for path, content in cls.github.files.items() if path.startswith("tests/")}
        customer_issue = cls.github.issues[cls.issue_sent.github_number]

        cls.github_pub.files.update(customer_files)
        area = env["business.area"].search([("name", "=", "Sales")], limit=1)
        cls.project_pub = cls.env["business.project"].create(
            {
                "name": "Implementare Odoo - RO Company",
                "code": "IMPL-T",
                "customer_id": cls.env.company.partner_id.id,
                "github_repo": cls.github_pub.repo,
                "github_token": "github_pat_11ABCDEFG0123456789",
                "github_role": "publisher",
            }
        )
        cls.project_pub.action_github_connect()
        process = env["business.process"].create(
            {"name": "Order to cash", "code": "BP-SAL-01", "project_id": cls.project_pub.id, "area_id": area.id}
        )
        for data in PROCESSES[0]["steps"]:
            env["business.process.step"].create(
                {"name": data["name"], "code": data["code"], "sequence": data["sequence"], "process_id": process.id}
            )
        cls.project_pub.action_github_publish()
        # în realitate issue-ul vine din baza clientului: cheia lui are alt prefix de bază
        cls.github_pub.add_issue(
            customer_issue["title"],
            re.sub(r"bp-key: [^:]+:", "bp-key: clientdb:", customer_issue["body"]),
            [label["name"] for label in customer_issue["labels"]],
        )
        cls.project_pub.action_github_sync()
        cls.test_pub = env["business.process.test"].search(
            [("process_id", "=", process.id), ("github_path", "!=", False)], limit=1
        )
        cls.issue_pub = env["business.issue"].search([("project_id", "=", cls.project_pub.id)], limit=1)

    # ------------------------------------------------------------------ shots
    def _form(self, record):
        return f"id={record.id}&model={record._name}&view_type=form"

    def _shots(self):
        outbox_action = self.project.action_github_view_outbox()
        outbox_action_rec = self.env["ir.actions.act_window"].create(
            {
                "name": "GitHub Outbox",
                "res_model": "business.github.outbox",
                "view_mode": "list",
                "domain": outbox_action["domain"],
            }
        )
        # same title as the action opened by the smart button, in both languages
        outbox_action_rec.update_field_translations("name", {"ro_RO": "Coadă de trimitere GitHub"})
        return [
            {
                "url": self._form(self.project_new),
                "name": "01_proiect_neconectat.png",
                "highlight": [
                    "div[name='github_repo']",
                    "div[name='github_role']",
                    "button[name='action_github_connect']",
                ],
            },
            {
                "url": self._form(self.project),
                "name": "02_proiect_conectat.png",
                "highlight": ["button[name='action_github_sync']", "div[name='github_sync_state']"],
            },
            {
                "url": self._form(self.project_error),
                "name": "03_eroare_conectare.png",
                "highlight": [".alert-danger"],
            },
            {
                "url": self._form(self.project_pub),
                "name": "04_proiect_publisher.png",
                "highlight": ["button[name='action_github_publish']"],
            },
            {
                "url": f"action={self.action_processes.id}&model=business.process&view_type=list",
                "name": "05_procese_sincronizate.png",
                "wait": ".o_list_view",
            },
            {
                "url": self._form(self.process),
                "name": "06_proces_doar_citire.png",
                "highlight": [".alert-info", "div[name='github_path']"],
                "hide_chatter": True,
            },
            {
                "url": self._form(self.test_run),
                "name": "07_test_uat.png",
                "highlight": ["div[name='test_step_ids']", "button[name='action_done']"],
                "hide_chatter": True,
            },
            {
                "url": self._form(self.test_done),
                "name": "08_test_inchis.png",
                "highlight": ["div[name='github_path']"],
                "hide_chatter": True,
            },
            {
                "url": self._form(self.issue_sent),
                "name": "09_problema_trimisa.png",
                "highlight": ["div[name='github_url']", "div.text-muted:has([name='github_number'])"],
            },
            {
                "url": self._form(self.issue_pending),
                "name": "10_problema_de_sincronizat.png",
                "highlight": [".ribbon"],
            },
            {
                "url": self._form(self.issue_talk),
                "name": "11_discutie.png",
                "highlight": [".o-mail-Message"],
                "hide_chatter": False,
                "full": True,
            },
            {
                "url": self._form(self.issue_closed),
                "name": "12_problema_inchisa.png",
                "highlight": ["div[name='closed_date']"],
            },
            {
                "url": self._form(self.test_pub),
                "name": "13_test_de_la_client.png",
                "highlight": [".alert-info"],
                "hide_chatter": True,
            },
            {
                "url": self._form(self.issue_pub),
                "name": "14_problema_de_la_client.png",
                "highlight": ["button[name='button_in_progress']"],
            },
            {
                "url": f"action={outbox_action_rec.id}&model=business.github.outbox&view_type=list",
                "name": "15_coada_trimitere.png",
                "wait": ".o_list_view",
                "highlight": ["button[name='action_retry']"],
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    # ------------------------------------------------------------------ GIF
    def _gif_steps(self):
        issue = self.env["business.issue"].create(
            {
                "name": "No delivery address",
                "description": "The invoice shows the billing address only.",
                "project_id": self.project.id,
                "process_id": self.process.id,
                "area_id": self.process.area_id.id,
                "raise_by_id": self.tester.id,
                "severity": "minor",
                "category": "defect",
            }
        )
        return [
            {"goto": self._form(self.project), "wait": ".o_form_view"},
            {"caption": "The implementation project is linked to GitHub", "hold": 2200},
            {"caption": "Processes come from Terrabit, read-only", "goto": self._form(self.process)},
            {"hold": 2200},
            {"caption": "The customer records the UAT results", "goto": self._form(self.test_run)},
            {"hold": 2200},
            {"caption": "An issue found in testing is sent to GitHub", "goto": self._form(issue)},
            {"click": "button[name='button_send']", "wait_after": "div[name='github_number']", "hold": 2500},
            {"caption": "Terrabit solves it in GitHub, Odoo follows", "goto": self._form(self.issue_talk)},
            {"hold": 2500},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        with self.github.patched():
            self.capture_gif(self._gif_steps(), lang="en_US")
