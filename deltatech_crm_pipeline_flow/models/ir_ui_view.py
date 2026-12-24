from lxml import etree

from odoo import fields, models

PIPELINE_FLOW_VALID_ATTRIBUTES = {
    "__validate__",  # ir.ui.view implementation detail
    "class",
    "js_class",
    "string",
    "measure",
}


class IrUiView(models.Model):
    _inherit = "ir.ui.view"

    type = fields.Selection(
        selection_add=[("pipeline_flow", "Pipeline Flow")],
        ondelete={"pipeline_flow": "cascade"},
    )

    def _validate_tag_pipeline_flow(self, node, name_manager, node_info):
        if not node_info["validate"]:
            return
        for child in node.iterchildren(tag=etree.Element):
            self._raise_view_error(self.env._("A pipeline flow view cannot have child nodes, got %s", child.tag), child)
        remaining = set(node.attrib) - PIPELINE_FLOW_VALID_ATTRIBUTES
        if remaining:
            self._raise_view_error(
                self.env._(
                    "Invalid attributes (%(invalid)s) in pipeline flow view. Attributes must be in (%(valid)s)",
                    invalid=", ".join(sorted(remaining)),
                    valid=", ".join(sorted(PIPELINE_FLOW_VALID_ATTRIBUTES)),
                ),
                node,
            )
        if node.get("measure", "count") not in ("count", "value"):
            self._raise_view_error(self.env._("The measure of a pipeline flow view must be 'count' or 'value'."), node)

    def _get_view_info(self):
        return {"pipeline_flow": {"icon": "fa fa-random"}} | super()._get_view_info()
