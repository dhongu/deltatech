import base64

from odoo.tests.common import TransactionCase


class TestWizardDownloadFile(TransactionCase):
    def setUp(self):
        super().setUp()
        self.wizard = self.env["wizard.download.file"].create(
            {
                "file_name": "test_file.txt",
                "data_file": base64.b64encode(b"Test file content"),
            }
        )

    def test_do_download_file(self):
        action = self.wizard.do_download_file()

        expected_url = f"/web/content?model=wizard.download.file&download=True&field=data_file&id={self.wizard.id}&filename=test_file.txt"  # noqa E501

        self.assertEqual(action["type"], "ir.actions.act_url")
        self.assertEqual(action["url"], expected_url)
        self.assertEqual(action["target"], "new")


class TestReportDirectDownload(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.report = cls.env["ir.actions.report"].create(
            {
                "name": "Test Direct Download",
                "model": "res.partner",
                "report_type": "qweb-pdf",
                "report_name": "base.test_direct_download",
                "direct_download": True,
            }
        )
        cls.partner = cls.env["res.partner"].create({"name": "Test Partner"})

    def test_direct_download_in_action_load(self):
        action = self.report._get_action_dict()
        self.assertIn("direct_download", action)
        self.assertTrue(action["direct_download"])

    def test_direct_download_in_report_action(self):
        action = self.report.report_action(self.partner, config=False)
        self.assertEqual(action["type"], "ir.actions.report")
        self.assertTrue(action["direct_download"])

        self.report.direct_download = False
        action = self.report.report_action(self.partner, config=False)
        self.assertFalse(action["direct_download"])
