# ©  2008-2026 Deltatech
# See README.rst file on addons root folder for license details

from odoo.tests.common import TransactionCase


class ExpensesCommon(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        # Basic company settings
        cls.company = cls.env.company
        cash_journal = cls.env["account.journal"].search(
            [("type", "=", "cash"), ("company_id", "=", cls.env.company.id)], limit=1
        )
        # Create accounts: Cash (5311), Cash advances (542), Expense (6xx)

        if not cash_journal:
            cash_journal = cls.env["account.journal"].create(
                {
                    "name": "Cash",
                    "code": "CASH",
                    "type": "cash",
                    "company_id": cls.company.id,
                }
            )

        cls.acc_cash = cash_journal.default_account_id

        cls.acc_542 = cls.env["account.account"].create(
            {
                "name": "Cash Advances",
                "code": "542TEST",
                "account_type": "asset_current",
            }
        )
        cls.acc_exp = cls.env["account.account"].create(
            {
                "name": "Expenses 6xx",
                "code": "625TEST",
                "account_type": "expense",
            }
        )
        cls.acc_payable = cls.env["account.account"].create(
            {
                "name": "Furnizori",
                "code": "401TEST",
                "account_type": "liability_payable",
                "reconcile": True,
            }
        )
        # Journals: cash journal uses cash account; advance/expense journal uses 542
        cls.cash_journal = cash_journal
        cls.adv_journal = cls.env["account.journal"].create(
            {
                "name": "Adv J",
                "code": "ADJ",
                "type": "general",
                "default_account_id": cls.acc_542.id,
                "company_id": cls.company.id,
            }
        )
        cls.diary_journal = cls.env["account.journal"].create(
            {
                "name": "Diem J",
                "code": "DMJ",
                "type": "general",
                "default_account_id": cls.acc_exp.id,
                "company_id": cls.company.id,
            }
        )
        # Purchase journal for vouchers
        cls.purchase_journal = cls.env["account.journal"].create(
            {
                "name": "Purch J",
                "code": "PUJ",
                "type": "purchase",
                "company_id": cls.company.id,
            }
        )
        # asigurăm țara fiscală RO (postarea moves verifică compatibilitatea taxă ↔ țară companie).
        # account_fiscal_country_id e setat EXPLICIT: în CI compania nu are plan de conturi RO, deci
        # nu derivă singură din country_id.
        cls.ro_country = cls.env.ref("base.ro")
        cls.company.write({"country_id": cls.ro_country.id, "account_fiscal_country_id": cls.ro_country.id})

        # grup de taxe cu aceeași țară ca taxele (validare account.tax: tax.country_id == group.country_id)
        cls.tax_group = cls.env["account.tax.group"].create(
            {"name": "TVA Test", "company_id": cls.company.id, "country_id": cls.ro_country.id}
        )
        # Taxa standard a modulului: TVA „pe deasupra" (price-excluded) — voucher-ul adaugă TVA peste net
        cls.tax_21 = cls.env["account.tax"].create(
            {
                "name": "TVA 21",
                "amount": 21.0,
                "amount_type": "percent",
                "price_include_override": "tax_excluded",
                "type_tax_use": "purchase",
                "company_id": cls.company.id,
                "tax_group_id": cls.tax_group.id,
                "country_id": cls.ro_country.id,
            }
        )
        # Taxă cu TVA inclus (pentru testarea ramurii de import „brut")
        cls.tax_incl_21 = cls.env["account.tax"].create(
            {
                "name": "TVA 21 incl",
                "amount": 21.0,
                "amount_type": "percent",
                "price_include_override": "tax_included",
                "type_tax_use": "purchase",
                "company_id": cls.company.id,
                "tax_group_id": cls.tax_group.id,
                "country_id": cls.ro_country.id,
            }
        )
        # Partners
        cls.employee_partner = cls.env["res.partner"].create({"name": "Angajat X"})
        cls.employee = cls.env["hr.employee"].create({"name": "Angajat X", "work_contact_id": cls.employee_partner.id})
        cls.supplier = cls.env["res.partner"].create({"name": "Furnizor Y", "is_company": True})
        cls.supplier.property_account_payable_id = cls.acc_payable.id
