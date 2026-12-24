# © 2026 Deltatech
# See README.rst file on addons root folder for license details
"""Capturile fișei consultant (RO) și ale readme/USAGE.md (EN), plus GIF-ul demo.

Rulare:

    ./odoo/odoo-bin -c odoo.conf -d <db> \
        -i deltatech_business_process_project,hr_timesheet,deltatech_doc_screenshots \
        --test-tags=/deltatech_business_process_project:TestProcessProjectScreenshots \
        --stop-after-init --http-port=8197 --gevent-port=8198
"""

import unittest

from odoo import Command
from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

MODULE = "deltatech_business_process_project"


@tagged("-at_install", "post_install", "fise_screenshots")
class TestProcessProjectScreenshots(ScreenshotCase or object):
    screenshots_module = MODULE

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="RO Company")
        env = cls.env
        cls.admin = env.ref("base.user_admin")
        cls.admin.group_ids += env.ref("deltatech_business_process.group_business_process_manager") + env.ref(
            "project.group_project_manager"
        )
        internal = [Command.set(env.ref("project.group_project_user").ids)]
        cls.ana, cls.radu = env["res.users"].create(
            [
                {"name": "Ana Popescu", "login": "bpp_ana", "group_ids": internal},
                {"name": "Radu Ionescu", "login": "bpp_radu", "group_ids": internal},
            ]
        )
        cls.sales, cls.stock = env["business.area"].create([{"name": "Vânzări"}, {"name": "Stocuri"}])
        # un proiect generat, cu lucru în curs, și unul pregătit pentru generare
        cls.done = cls._create_project("Implementare Mobila Nord", "Mobila Nord SRL", "MN")
        cls.done.with_user(cls.admin)._generate_odoo_tasks(cls.done.process_ids)
        cls._set_progress()
        cls.new = cls._create_project("Implementare Ferma Verde", "Ferma Verde SRL", "FV")
        (cls.done + cls.new).calculate_total_project_duration()
        env.flush_all()

    @classmethod
    def _create_project(cls, name, customer, prefix):
        project = cls.env["business.project"].create(
            {
                "name": name,
                "code": prefix,
                "customer_id": cls.env["res.partner"].create({"name": customer, "is_company": True}).id,
                "project_manager_id": cls.ana.partner_id.id,
                "date_start": "2026-01-12",
                "date_go_live": "2026-06-30",
            }
        )
        processes = [
            ("Ofertare și comandă", cls.sales, cls.ana, ["Creare ofertă", "Confirmare comandă", "Facturare"], 6, 2),
            ("Retur de la client", cls.sales, cls.ana, ["Înregistrare retur", "Notă de credit"], 3, 1),
            ("Recepție marfă", cls.stock, cls.radu, ["Recepție cantitativă", "Etichetare", "Depozitare"], 4, 2),
            ("Inventar", cls.stock, cls.radu, ["Pregătire liste", "Numărare", "Validare diferențe"], 5, 1),
        ]
        cls.env["business.process"].create(
            [
                {
                    "name": title,
                    "code": f"{prefix}-{index:02d}",
                    "project_id": project.id,
                    "area_id": area.id,
                    "responsible_id": user.partner_id.id,
                    "configuration_duration": configuration,
                    "testing_duration": testing,
                    "step_ids": [
                        Command.create(
                            {
                                "name": step,
                                "code": f"{prefix}-{index:02d}-{number}",
                                "sequence": number * 10,
                                "responsible_id": user.partner_id.id,
                            }
                        )
                        for number, step in enumerate(steps, start=1)
                    ],
                }
                for index, (title, area, user, steps, configuration, testing) in enumerate(processes, start=1)
            ]
        )
        return project

    @classmethod
    def _set_progress(cls):
        todo, doing, done = cls.done.odoo_project_id.type_ids.sorted("sequence")
        for stage, name in zip((todo, doing, done), ("De făcut", "În lucru", "Finalizat"), strict=True):
            stage.with_context(lang="ro_RO").name = name
        processes = cls.done.process_ids.sorted("code")
        cls.order_process = processes[0]
        for process, closed in zip(processes, (2, 2, 1, 0), strict=True):
            tasks = process.odoo_task_ids
            parent = tasks.filtered(lambda t: not t.business_process_step_id)
            steps = (tasks - parent).sorted("sequence")
            steps[:closed].write({"state": "1_done", "stage_id": done.id})
            if closed == len(steps):
                parent.write({"state": "1_done", "stage_id": done.id})
            elif closed:
                parent.stage_id = doing

    def _record_url(self, record, menu):
        return f"id={record.id}&model={record._name}&view_type=form&menu_id={self.env.ref(menu).id}"

    def _shots(self):
        bp_menu = "deltatech_business_process.menu_business_process_app"
        pm_menu = "project.menu_main_pm"
        process_action = self.env.ref("deltatech_business_process.action_business_process")
        parent = self.order_process.odoo_task_ids.filtered(lambda t: not t.business_process_step_id)
        generate = "button[name='action_generate_tasks']"
        smart = "button[name='action_view_odoo_tasks']"
        return [
            {
                "url": self._record_url(self.new, bp_menu),
                "name": "01_proiect_generare.png",
                "wait": generate,
                "highlight": [generate],
                "settle": 1500,
            },
            {
                "url": self._record_url(self.new, bp_menu),
                "name": "02_alegere_procese.png",
                "wait": generate,
                "click_btn": generate,
                "wait_after": ".modal button[name='action_generate']",
                "highlight": [".modal div[name='process_ids']", ".modal button[name='action_generate']"],
                "settle": 1500,
            },
            {
                "url": self._record_url(self.done, bp_menu),
                "name": "03_sarcini_proiect.png",
                "wait": smart,
                "click_btn": smart,
                "wait_after": ".o_kanban_view .o_kanban_record",
                "settle": 2000,
            },
            {
                "url": self._record_url(parent, pm_menu),
                "name": "04_sarcina_proces.png",
                "wait": "div[name='business_process_id']",
                "click_tab": {"ro_RO": "Subsarcini", "en_US": "Sub-tasks"},
                "highlight": ["div[name='business_process_id']", "div[name='child_ids']"],
                "settle": 1500,
            },
            {
                "url": self._record_url(self.order_process, bp_menu),
                "name": "05_progres_proces.png",
                "wait": smart,
                "highlight": [smart],
                "settle": 1500,
            },
            {
                "url": f"action={process_action.id}&menu_id={self.env.ref(bp_menu).id}",
                "name": "06_progres_lista.png",
                "wait": ".o_list_view",
                "settle": 1500,
            },
        ]

    def test_capture_fise(self):
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        bp_menu = "deltatech_business_process.menu_business_process_app"
        generate = "button[name='action_generate_tasks']"
        process_action = self.env.ref("deltatech_business_process.action_business_process")
        return [
            {"goto": self._record_url(self.new, bp_menu), "wait": generate},
            {"caption": "The processes of the project are already documented", "hold": 2200},
            {"caption": "One click prepares the tasks", "click": generate, "wait_after": ".modal .o_data_row"},
            {"caption": "Only the selected processes are generated", "hold": 2200},
            {"click": ".modal button[name='action_generate']", "wait_after": ".o_kanban_view .o_kanban_record"},
            {"caption": "Each process is now a task, with its steps inside", "hold": 2800},
            {
                "goto": f"action={process_action.id}&menu_id={self.env.ref(bp_menu).id}",
                "wait": ".o_list_view .o_data_row",
            },
            {"caption": "The list shows how much of each process is closed", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):
        self.capture_gif(self._gif_steps(), lang="en_US")
