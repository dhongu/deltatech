import {BurgerMenuDialog} from "@point_of_sale/app/components/navbar/burger_menu/burger_menu_dialog";
import {ExpenseCashOutPopup} from "@deltatech_expenses_pos/expense_cash_out_popup.esm";
import {patch} from "@web/core/utils/patch";

patch(BurgerMenuDialog.prototype, {
    // The server checks the same rule: the user of the session or a manager.
    get showExpenseCashOutButton() {
        const {config, session, user, accessRight} = this.pos;
        const isManager = user?._role === "manager";
        const isSessionUser = user?.id === (session.user_id?.id ?? session.user_id);
        return Boolean(
            config.cash_control && config.expenses_cash_out && accessRight.canCashMove && (isManager || isSessionUser)
        );
    },

    async openExpenseCashOut() {
        const data = await this.pos.data.call("pos.session", "get_expense_cash_out_data", [[this.pos.session.id]]);
        this.dialog.add(ExpenseCashOutPopup, {data});
    },
});
