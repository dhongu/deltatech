# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

import logging

from odoo import SUPERUSER_ID, api

_logger = logging.getLogger(__name__)


def migrate(cr, version):
    """Mapează partenerii vechi (x_old_partner_id) la `hr.employee` prin
    `work_contact_id`; creează angajatul dacă nu există. Populează apoi
    `employee_id` (hr.employee) și `partner_id` (related stored)."""
    if not version:
        return

    cr.execute(
        """
        SELECT 1 FROM information_schema.columns
        WHERE table_name = 'deltatech_expenses_deduction'
          AND column_name = 'x_old_partner_id'
        """
    )
    if not cr.fetchone():
        return

    env = api.Environment(cr, SUPERUSER_ID, {})
    Employee = env["hr.employee"]

    # Atribuirea se face pe perechea (partener, companie a decontului): angajatul se caută
    # și se creează în compania decontului, iar UPDATE-ul atinge doar deconturile ei.
    cr.execute(
        """
        SELECT DISTINCT x_old_partner_id, company_id
        FROM deltatech_expenses_deduction
        WHERE x_old_partner_id IS NOT NULL
        """
    )
    pairs = cr.fetchall()

    Partner = env["res.partner"]
    for partner_id, company_id in pairs:
        partner = Partner.browse(partner_id).exists()
        if not partner:
            continue
        employee = Employee.with_context(active_test=False).search(
            [("work_contact_id", "=", partner.id), ("company_id", "=", company_id)], limit=1
        )
        if not employee:
            employee = Employee.with_company(company_id).create(
                {
                    "name": partner.name or "Angajat",
                    "work_contact_id": partner.id,
                    "company_id": company_id,
                }
            )
            _logger.info(
                "deltatech_expenses: creat hr.employee %s pentru partenerul %s în compania %s",
                employee.id,
                partner.id,
                company_id,
            )

        cr.execute(
            """
            UPDATE deltatech_expenses_deduction
            SET employee_id = %s
            WHERE x_old_partner_id = %s AND company_id = %s
            """,
            (employee.id, partner.id, company_id),
        )

    # partner_id este related stored la employee_id.work_contact_id, deci
    # egal cu partenerul original — îl setăm direct pentru rândurile migrate
    cr.execute(
        """
        UPDATE deltatech_expenses_deduction
        SET partner_id = x_old_partner_id
        WHERE x_old_partner_id IS NOT NULL
        """
    )

    # curățăm coloana temporară
    cr.execute("ALTER TABLE deltatech_expenses_deduction DROP COLUMN x_old_partner_id")
    _logger.info("deltatech_expenses: migrare res.partner -> hr.employee finalizată")
