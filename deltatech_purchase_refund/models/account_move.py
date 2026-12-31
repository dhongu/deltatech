# ©  2026 Terrabit
# See README.rst file on addons root folder for license details

from odoo import models
from odoo.tools.float_utils import float_is_zero

SECTION_LEVEL = {"line_section": 1, "line_subsection": 2}


class AccountMove(models.Model):
    _inherit = "account.move"

    def _remove_empty_purchase_lines(self):
        """Remove the lines that belong to the other document, with the sections left without products."""
        precision = self.env["decimal.precision"].precision_get("Product Unit")
        to_remove = self.env["account.move.line"]
        for move in self:
            sections = {}  # level: section or subsection that is open at the current line
            used = self.env["account.move.line"]
            headers = []  # (section or note, the section it depends on)
            for line in move.invoice_line_ids.sorted(lambda line: (line.sequence, line.id)):
                level = SECTION_LEVEL.get(line.display_type)
                if level:
                    sections = {key: section for key, section in sections.items() if key < level}
                    sections[level] = line
                    headers.append((line, line))
                elif line.display_type == "line_note":
                    # a note outside the sections stays on both documents
                    if sections:
                        headers.append((line, sections[max(sections)]))
                elif float_is_zero(line.quantity, precision_digits=precision):
                    to_remove |= line
                else:
                    used |= self.env["account.move.line"].union(*sections.values())
            to_remove |= self.env["account.move.line"].union(
                *[line for line, section in headers if section not in used]
            )
        to_remove.unlink()

    def _message_post_split_refund(self, other):
        """Link in the chatter to the other document created from the same orders."""
        for move in self:
            for document in other:
                link = document._get_html_link()
                if move.move_type == "in_refund":
                    body = self.env._("The quantities to bill of the same purchase orders are on %s.", link)
                else:
                    body = self.env._("The quantities to refund of the same purchase orders are on %s.", link)
                move.message_post(body=body)
