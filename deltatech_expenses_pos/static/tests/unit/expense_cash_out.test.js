import {describe, expect, test} from "@odoo/hoot";
import {click, waitFor} from "@odoo/hoot-dom";
import {onRpc, patchWithCleanup} from "@web/../tests/web_test_helpers";
import {BurgerMenuDialog} from "@point_of_sale/app/components/navbar/burger_menu/burger_menu_dialog";
import {ExpenseCashOutPopup} from "@deltatech_expenses_pos/expense_cash_out_popup.esm";
import {definePosModels} from "@point_of_sale/../tests/unit/data/generate_model_definitions";
import {mountPosDialog, setupPosEnv} from "@point_of_sale/../tests/unit/utils";

definePosModels();

const DATA = {
    categories: [
        {id: 1, name: "Taxi", needs_deduction: false},
        {id: 2, name: "Materials", needs_deduction: true},
    ],
    employees: [{id: 7, name: "Dan Moldovan"}],
    allow_advance: true,
    limit: 100,
    document_required: false,
};

async function mountPopup(data = {}) {
    await setupPosEnv();
    return mountPosDialog(ExpenseCashOutPopup, {close: () => null, data: {...DATA, ...data}});
}

describe("deltatech_expenses_pos", () => {
    test("the employee is asked only when an expense report is needed", async () => {
        const popup = await mountPopup();
        Object.assign(popup.state, {amount: "50", reason: "Taxi", categoryId: "1"});
        expect(popup.needsEmployee).toBe(false);
        expect(popup.isValidCashMove()).toBe(true);

        popup.state.withVat = true;
        expect(popup.needsEmployee).toBe(true);
        expect(popup.isValidCashMove()).toBe(false);
        popup.state.employeeId = "7";
        expect(popup.isValidCashMove()).toBe(true);

        Object.assign(popup.state, {withVat: false, categoryId: "2", employeeId: ""});
        expect(popup.needsEmployee).toBe(true);
        expect(popup.isValidCashMove()).toBe(false);
    });

    test("a payment over the limit or without a category cannot be confirmed", async () => {
        const popup = await mountPopup();
        Object.assign(popup.state, {amount: "100", reason: "Taxi", categoryId: "1"});
        expect(popup.isValidCashMove()).toBe(true);
        popup.state.amount = "100.5";
        expect(popup.overLimit).toBe(true);
        expect(popup.isValidCashMove()).toBe(false);
        Object.assign(popup.state, {amount: "10", categoryId: ""});
        expect(popup.isValidCashMove()).toBe(false);
    });

    test("the receipt is required for an expense, not for an advance", async () => {
        const popup = await mountPopup({document_required: true});
        Object.assign(popup.state, {amount: "50", reason: "Taxi", categoryId: "1"});
        expect(popup.isValidCashMove()).toBe(false);
        popup.state.document = {name: "bon.jpg", data: "AAAA"};
        expect(popup.isValidCashMove()).toBe(true);
        Object.assign(popup.state, {expenseType: "advance", employeeId: "7", document: null});
        expect(popup.isValidCashMove()).toBe(true);
    });

    test("the payment is sent with the standard cash out", async () => {
        const popup = await mountPopup();
        const document = {name: "bon.jpg", data: "AAAA"};
        Object.assign(popup.state, {expenseType: "advance", employeeId: "7", withVat: true, categoryId: "1", document});
        const payload = popup._prepareTryCashInOutPayload("out", 50, "Tools", 3);
        expect(payload.slice(1)).toEqual(["out", 50, "Tools", 3]);
        expect(popup._getCashInOutExtraParams().expense).toEqual({
            type: "advance",
            category_id: false,
            employee_id: 7,
            with_vat: false,
            document,
        });
    });

    test("the confirmation calls the standard method with the expense as an extra parameter", async () => {
        const store = await setupPosEnv();
        patchWithCleanup(store.ticketPrinter, {printCashMoveReceipt: async () => true});
        onRpc("pos.session", "try_cash_in_out", ({args, kwargs}) => {
            expect.step([args.slice(1, 4), kwargs.expense.category_id, kwargs.expense.type]);
            return true;
        });
        const popup = await mountPosDialog(ExpenseCashOutPopup, {close: () => null, data: DATA});
        Object.assign(popup.state, {amount: "50", reason: "Taxi", categoryId: "1"});
        await waitFor(".modal .confirm:enabled");
        await popup.confirm();
        expect.verifySteps([[["out", 50, "Taxi"], 1, "expense"]]);
    });

    test("the menu of the POS opens the popup when the option is active", async () => {
        const store = await setupPosEnv();
        onRpc("pos.session", "get_expense_cash_out_data", () => DATA);
        store.config.expenses_cash_out = true;
        const props = {close: () => null, openCustomerDisplay: () => null, openLnaPopup: () => null};
        const menu = await mountPosDialog(BurgerMenuDialog, props);
        store.config.expenses_cash_out = false;
        expect(menu.showExpenseCashOutButton).toBe(false);
        store.config.expenses_cash_out = true;
        expect(menu.showExpenseCashOutButton).toBe(true);
        await waitFor("button:contains(Expense from Drawer)");
        await click("button:contains(Expense from Drawer)");
        await waitFor(".o_expense_cash_out #expense_category");
        expect(".o_expense_cash_out #expense_category option").toHaveCount(3);
    });
});
