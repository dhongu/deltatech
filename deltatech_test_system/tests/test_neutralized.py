# ©  2024 Deltatech
#              Dorin Hongu <dhongu(@)gmail(.)com
# See README.rst file on addons root folder for license details

from unittest.mock import patch

from odoo.exceptions import UserError
from odoo.tests.common import TransactionCase

PARAM = "database.is_neutralized"
SETTINGS = "odoo.addons.deltatech_test_system.models.res_config_settings.ResConfigSettings.neutralize_database"


class TestNeutralized(TransactionCase):
    def setUp(self):
        super().setUp()
        self.env["ir.config_parameter"].sudo().set_param(PARAM, False)
        self.config_settings = self.env["res.config.settings"].create({"database_is_neutralized": True})

    def test_neutralized(self):
        self.assertTrue(self.config_settings.database_is_neutralized)

    def test_neutralization_requires_confirmation(self):
        """Fără confirmare scripturile de neutralizare nu rulează."""
        with patch(SETTINGS) as neutralize, self.assertRaises(UserError):
            self.config_settings.set_values()
        neutralize.assert_not_called()

    def test_neutralization_with_confirmation(self):
        self.config_settings.confirm_neutralization = True
        with patch(SETTINGS) as neutralize:
            self.config_settings.set_values()
        neutralize.assert_called_once()
