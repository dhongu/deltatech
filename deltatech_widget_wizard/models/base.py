# © 2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.exceptions import AccessError

STEP_VALIDATE_PREFIX = "_step_validate_"


class Base(models.AbstractModel):
    _inherit = "base"

    def step_wizard_validate(self, method, values=None):
        """Run the Python check of a step of a step wizard.

        Called by the ``step_wizard`` form view when leaving a ``<page>`` that has
        ``step_validate="<method>"``. The method runs on a new record built from the values
        typed so far (nothing is written); it blocks the step by raising ``UserError`` or
        ``ValidationError``.

        :param str method: method of the wizard model; its name must start with
            ``_step_validate_``
        :param dict values: the values of the wizard, as sent by the form view
        """
        if not self._transient:
            raise AccessError(self.env._("Step validation is only available on wizards."))
        if (
            not isinstance(method, str)
            or not method.startswith(STEP_VALIDATE_PREFIX)
            or not callable(getattr(type(self), method, None))
        ):
            raise AccessError(
                self.env._("%(method)s is not a step validation method of %(model)s.", method=method, model=self._name)
            )
        origin = self[:1]
        if origin:
            origin.check_access("write")
        else:
            self.check_access("create")
        values = dict(values or {})
        values.pop("id", None)
        record = self.new(values, origin=origin or None)
        getattr(record, method)()
        return True
