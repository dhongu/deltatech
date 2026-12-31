import {CashMovePopup} from "@point_of_sale/app/components/popups/cash_move_popup/cash_move_popup";
import {t, useProps} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {getDataURLFromFile} from "@web/core/utils/urls";

const DOCUMENT_MAX_SIZE = 10 * 1024 * 1024;

// The standard "Cash Out" with more data: the confirmation, the receipt, the cashier (pos_hr) and
// the fiscal printer modules patched on CashMovePopup work here without any change.
export class ExpenseCashOutPopup extends CashMovePopup {
    static template = "deltatech_expenses_pos.ExpenseCashOutPopup";
    props = useProps({
        confirmKey: t.string().optional(),
        close: t.function(),
        getPayLoad: t.function().optional(),
        data: t.object(),
    });

    setup() {
        super.setup();
        const {categories, allow_advance} = this.props.data;
        Object.assign(this.state, {
            type: "out",
            expenseType: categories.length || !allow_advance ? "expense" : "advance",
            categoryId: "",
            employeeId: "",
            withVat: false,
            document: null,
        });
    }

    get isAdvance() {
        return this.state.expenseType === "advance";
    }

    get selectedCategory() {
        return this.props.data.categories.find((category) => category.id === Number(this.state.categoryId));
    }

    get needsEmployee() {
        return this.isAdvance || this.state.withVat || Boolean(this.selectedCategory?.needs_deduction);
    }

    get documentRequired() {
        return !this.isAdvance && this.props.data.document_required;
    }

    get overLimit() {
        const {limit} = this.props.data;
        return Boolean(limit) && this.amount > limit;
    }

    get amount() {
        const {amount} = this.state;
        return this.pos.isValidFloat(amount) ? this.pos.parseCurrency(amount) : 0;
    }

    async onDocumentChange(ev) {
        const file = ev.target.files[0];
        this.state.document = null;
        if (!file) {
            return;
        }
        if (file.size > DOCUMENT_MAX_SIZE) {
            ev.target.value = "";
            this.notification.add(_t("The document is larger than 10 MB."), {type: "danger"});
            return;
        }
        const url = await getDataURLFromFile(file);
        this.state.document = {name: file.name, data: url.split(",")[1]};
    }

    isValidCashMove() {
        return (
            super.isValidCashMove() &&
            this.amount > 0 &&
            !this.overLimit &&
            (!this.documentRequired || Boolean(this.state.document)) &&
            (this.isAdvance || Boolean(this.selectedCategory)) &&
            (!this.needsEmployee || Boolean(this.state.employeeId))
        );
    }

    _getCashInOutExtraParams() {
        const expense = {
            type: this.state.expenseType,
            category_id: this.isAdvance ? false : Number(this.state.categoryId),
            employee_id: this.needsEmployee ? Number(this.state.employeeId) : false,
            with_vat: !this.isAdvance && this.state.withVat,
            document: this.state.document,
        };
        return {...super._getCashInOutExtraParams(), expense};
    }
}
