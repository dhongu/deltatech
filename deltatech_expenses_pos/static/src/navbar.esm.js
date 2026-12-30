import {ExpenseCashOutPopup} from "@deltatech_expenses_pos/expense_cash_out_popup.esm";
import {Navbar} from "@point_of_sale/app/components/navbar/navbar";
import {patch} from "@web/core/utils/patch";

patch(Navbar.prototype, {
    // The server checks the same rule: the user of the session or a manager.
    get showExpenseCashOutButton() {
        const {config, session, user, cashier} = this.pos;
        const isManager = user?._role === "manager";
        const isSessionUser = user?.id === (session.user_id?.id ?? session.user_id);
        return Boolean(
            config.cash_control &&
                config.expenses_cash_out &&
                cashier?._role !== "minimal" &&
                (isManager || isSessionUser)
        );
    },

    async openExpenseCashOut() {
        const data = await this.pos.data.call("pos.session", "get_expense_cash_out_data", [[this.pos.session.id]]);
        this.dialog.add(ExpenseCashOutPopup, {data});
    },
});
