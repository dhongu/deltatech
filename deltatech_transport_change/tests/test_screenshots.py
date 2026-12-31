# ©  2026 Terrabit
# See README.rst file on addons root folder for license details
#
# Capturi de ecran pentru fișa „Transportul configurărilor între baze prin Git": în RO pentru
# fișă și în EN (static/description/en/) pentru readme/USAGE.md, plus GIF-ul demo (en/demo.gif).
#
# Depozitul Git este unul local, gol (bare), creat într-un director temporar, cu un modul țintă
# minimal. Pe ecran depozitul are o adresă HTTPS fictivă; adresa cu credențiale pe care modulul o
# folosește la clonare și la push este înlocuită în test cu calea depozitului local, ca exportul
# să meargă cap-coadă fără niciun server Git.
#
# Rulare (TMPDIR ține clonele temporare într-un director ales):
#   ./odoo/odoo-bin -c odoo.conf -d <db> -i deltatech_transport_change,deltatech_doc_screenshots \
#       --test-tags=/deltatech_transport_change:TestTransportChangeScreenshots --stop-after-init \
#       --http-port=8987 --gevent-port=8988
import os
import shutil
import tempfile
import unittest
from unittest.mock import patch

from odoo.tests import tagged

try:
    from odoo.addons.deltatech_doc_screenshots.tests.screenshot_case import ScreenshotCase
except ImportError:
    ScreenshotCase = None

try:
    import git  # GitPython
except ImportError:  # pragma: no cover
    git = None

TARGET_MODULE = "firma_configurari"
BRANCH = "main"

# Bifează rândurile listei și deschide meniul Acțiuni.
SELECT_ALL_AND_OPEN_ACTIONS = """async () => {
    const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
    for (let i = 0; i < 40 && document.querySelectorAll('.o_data_row').length < 2; i++) {
        await sleep(250);
    }
    await sleep(500);
    document.querySelector('thead .o_list_record_selector input').click();
    await sleep(600);
    for (let i = 0; i < 20 && !document.querySelector('.o_cp_action_menus [data-hotkey="u"]'); i++) {
        await sleep(250);
    }
    document.querySelector('.o_cp_action_menus [data-hotkey="u"]').click();
    await sleep(900);
}"""


@tagged("-at_install", "post_install", "fise_screenshots")
class TestTransportChangeScreenshots(ScreenshotCase or object):
    screenshots_module = "deltatech_transport_change"

    @classmethod
    def setUpClass(cls):
        if ScreenshotCase is None:
            raise unittest.SkipTest("deltatech_doc_screenshots indisponibil")
        if git is None:
            raise unittest.SkipTest("GitPython indisponibil")
        super().setUpClass()
        cls.prepare_ro_company(name="Demo Distribuție SRL")
        env = cls.env

        cls.bare_path = cls._make_target_repo()
        repo_class = type(env["transport.repo"])
        cls.startClassPatcher(
            patch.object(repo_class, "_credentialized_url", lambda self, url: cls.bare_path, create=False)
        )

        cls.repo = env["transport.repo"].create(
            {
                "name": "Configurări Demo Distribuție",
                "module_name": TARGET_MODULE,
                "repo_url": "https://git.exemplu.ro/demo-distributie/configurari-odoo.git",
                "repo_branch": BRANCH,
                "credential_type": "https",
                "username": "odoo-transport",
                "password": "token-demo-0000",
            }
        )

        Category = env["res.partner.category"]
        parent = Category.create({"name": "Distribuitori"})
        Category.create({"name": "Distribuitori zona Vest", "parent_id": parent.id, "color": 4})
        Category.create({"name": "Distribuitori zona Est", "parent_id": parent.id, "color": 2})

        tag_model = env["ir.model"]._get("res.partner.category")
        tag_fields = env["ir.model.fields"].search(
            [("model_id", "=", tag_model.id), ("name", "in", ["name", "parent_id", "color"])]
        )
        cls.cfg = env["transport.config"].create(
            {
                "name": "Etichete contacte",
                "model_id": tag_model.id,
                "field_ids": [(6, 0, tag_fields.ids)],
                "domain": "[('name', 'ilike', 'Distribuitori')]",
                "repo_id": cls.repo.id,
            }
        )
        stage_model = env["ir.model"]._get("res.partner.industry")
        cls.cfg_industry = env["transport.config"].create(
            {
                "name": "Sectoare de activitate",
                "model_id": stage_model.id,
                "field_ids": [
                    (
                        6,
                        0,
                        env["ir.model.fields"]
                        .search([("model_id", "=", stage_model.id), ("name", "in", ["name", "full_name"])])
                        .ids,
                    )
                ],
                "domain": "[]",
                "repo_id": cls.repo.id,
            }
        )
        cls.config_action = env.ref("deltatech_transport_change.action_transport_config")
        cls.config_menu = env.ref("deltatech_transport_change.menu_transport_config")
        cls.repo_action = env.ref("deltatech_transport_change.action_transport_repo")
        cls.repo_menu = env.ref("deltatech_transport_change.menu_transport_repo")
        env.flush_all()

    @classmethod
    def _make_target_repo(cls):
        """Depozit bare cu ramura ``main`` și un modul țintă minimal, șters la final."""
        root = tempfile.mkdtemp(prefix="transport_screenshots_")
        cls.addClassCleanup(shutil.rmtree, root, ignore_errors=True)
        bare = os.path.join(root, "configurari-odoo.git")
        work = os.path.join(root, "work")
        git.Repo.init(bare, bare=True, initial_branch=BRANCH).close()
        repo = git.Repo.init(work, initial_branch=BRANCH)
        # închis la final: altfel procesele persistente `git cat-file` rămân după test
        cls.addClassCleanup(repo.close)
        with repo.config_writer() as cw:
            cw.set_value("user", "name", "Demo Distributie")
            cw.set_value("user", "email", "it@demo-distributie.example")
        module = os.path.join(work, TARGET_MODULE)
        os.makedirs(module)
        with open(os.path.join(module, "__init__.py"), "w", encoding="utf-8"):
            pass
        with open(os.path.join(module, "__manifest__.py"), "w", encoding="utf-8") as f:
            f.write(
                '{\n    "name": "Configurări Demo Distribuție",\n    "version": "19.0.1.0.0",\n'
                '    "depends": ["contacts"],\n    "data": [],\n    "license": "LGPL-3",\n}\n'
            )
        repo.git.add(A=True)
        repo.index.commit("Modul de configurări")
        repo.create_remote("origin", bare).push(refspec=f"{BRANCH}:{BRANCH}")
        return bare

    def _form(self, record, action, menu):
        return f"action={action.id}&menu_id={menu.id}&model={record._name}&id={record.id}&view_type=form"

    def _shots(self):
        return [
            {
                "url": self._form(self.repo, self.repo_action, self.repo_menu),
                "name": "01_depozit_git.png",
                "wait": ".o_form_view div[name='repo_url']",
                "highlight": [
                    "div[name='module_name']",
                    "div[name='repo_url']",
                    "div[name='repo_branch']",
                    "div[name='credential_type']",
                    "div[name='password']",
                ],
            },
            {
                "url": self._form(self.cfg, self.config_action, self.config_menu),
                "name": "02_configurare_export.png",
                "wait": ".o_form_view div[name='field_ids']",
                "highlight": [
                    "div[name='model_id']",
                    "div[name='field_ids']",
                    "div[name='domain']",
                    "div[name='repo_id']",
                    ".o_form_statusbar button[name='action_export_csv']",
                ],
            },
            {
                "url": self._form(self.cfg, self.config_action, self.config_menu),
                "name": "03_rezultat_export.png",
                "wait": ".o_form_statusbar button[name='action_export_csv']",
                "click_btn": ".o_form_statusbar button[name='action_export_csv']",
                "wait_after": ".o_notification",
                "settle": 1200,
                "highlight": [".o_notification"],
            },
            {
                # formularul nu se reîncarcă după export: rezultatul apare la redeschidere
                "url": self._form(self.cfg, self.config_action, self.config_menu),
                "name": "04_jurnal_export.png",
                "wait": ".o-mail-Message .o-mail-AttachmentContainer, .o-mail-Message .o-mail-AttachmentCard",
                "hide_chatter": False,
                "settle": 2000,
                "highlight": [
                    "div[name='last_export']",
                    ".o-mail-Message:has-text('CSV export generated') .o-mail-Message-content",
                    ".o-mail-Message:has-text('Commit & push') .o-mail-Message-content",
                ],
            },
            {
                "url": f"action={self.config_action.id}&menu_id={self.config_menu.id}",
                "name": "05_export_din_lista.png",
                "wait": ".o_list_view .o_data_row",
                "eval": SELECT_ALL_AND_OPEN_ACTIONS,
                "eval_wait": 1200,
                "highlight": [
                    {
                        "ro_RO": ".o-dropdown--menu .o-dropdown-item:has-text('Export CSV')",
                        "en_US": ".o-dropdown--menu .o-dropdown-item:has-text('Export CSV')",
                    }
                ],
            },
        ]

    def test_capture_fise(self):  # RO -> static/description/, pentru fișă
        self.capture_screenshots(self._shots())

    def test_capture_usage(self):  # EN -> static/description/en/, pentru readme/USAGE.md
        self.capture_screenshots(self._shots(), lang="en_US")

    def _gif_steps(self):
        return [
            {"goto": self._form(self.cfg, self.config_action, self.config_menu), "wait": "div[name='field_ids']"},
            {"caption": "A configuration names a model, its fields and a domain", "hold": 1800},
            {"move": "div[name='field_ids']", "hold": 900},
            {"caption": "The target repository holds the Odoo module", "move": "div[name='repo_id']", "hold": 1500},
            {"caption": "One click writes the CSV and pushes the commit"},
            {
                "click": ".o_form_statusbar button[name='action_export_csv']",
                "wait_after": ".o_notification",
                "hold": 1800,
            },
            {
                # GIF-ul ascunde chatter-ul; după redeschidere se vede data exportului
                "goto": self._form(self.cfg, self.config_action, self.config_menu),
                "wait": "div[name='last_export']",
                "caption": "Last Export shows the push reached the repository",
            },
            {"move": "div[name='last_export']", "hold": 2800},
            {"caption": "", "hide_cursor": True, "hold": 600},
        ]

    def test_capture_gif(self):  # pagina de Apps e în engleză -> static/description/en/demo.gif
        self.capture_gif(self._gif_steps(), lang="en_US")
