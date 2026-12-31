import {describe, expect, test} from "@odoo/hoot";
import {contains, defineModels, fields, models, mountViewInDialog, onRpc} from "@web/../tests/web_test_helpers";

class Wizard extends models.Model {
    _name = "step.wizard.test";

    name = fields.Char({string: "Name", required: true});
    code = fields.Char({string: "Code"});
    kind = fields.Selection({
        string: "Kind",
        selection: [
            ["a", "Alpha"],
            ["b", "Beta"],
        ],
        default: "b",
    });
    note = fields.Char({string: "Note", required: true});
    done = fields.Boolean({string: "Done"});
    state = fields.Selection({
        string: "State",
        selection: [
            ["choose", "Choose"],
            ["get", "Get"],
        ],
        default: "choose",
    });
}

defineModels([Wizard]);

const ARCH = `
    <form js_class="step_wizard">
        <field name="state" invisible="1"/>
        <notebook invisible="state != 'choose'" %NOTEBOOK%>
            <page string="General" name="general">
                <group>
                    <field name="name"/>
                    <field name="code" string="Short code"/>
                    <field name="kind"/>
                </group>
            </page>
            <page string="Details" name="details" %VALIDATE%>
                <group>
                    <field name="note"/>
                    <field name="done"/>
                </group>
            </page>
        </notebook>
        <div class="o_result" invisible="state != 'get'">Done</div>
        <footer>
            <button name="action_confirm" type="object" string="Confirm" class="btn-primary o_confirm"/>
            <button special="cancel" string="Cancel" class="o_cancel"/>
        </footer>
    </form>`;

function arch({notebook = "", validate = ""} = {}) {
    return ARCH.replace("%NOTEBOOK%", notebook).replace("%VALIDATE%", validate);
}

async function mountWizard(options = {}) {
    await mountViewInDialog({
        type: "form",
        resModel: "step.wizard.test",
        arch: arch(options),
        ...(options.resId ? {resId: options.resId} : {}),
    });
}

describe("StepWizard (desktop)", () => {
    test.tags("desktop");
    test("CA1: progress bar with numbered steps, only the first page shown", async () => {
        await mountWizard();
        expect(".o_step_wizard_progress .o_step_wizard_step").toHaveCount(3);
        expect(".o_step_wizard_step:eq(0)").toHaveClass("o_step_current");
        expect(".o_step_wizard_step:eq(0) .o_step_wizard_marker").toHaveText("1");
        expect(".o_step_wizard_step:eq(2) .o_step_wizard_title").toHaveText("Summary");
        expect(".o_field_widget[name=name]").toHaveCount(1);
        expect(".o_field_widget[name=note]").toHaveCount(0);
        expect(".o_notebook_headers").toHaveCount(0);
    });

    test.tags("desktop");
    test("CA2: first step footer: Next and Cancel, no Back, no confirm", async () => {
        await mountWizard();
        expect(".modal-footer .o_step_wizard_next").toHaveCount(1);
        expect(".modal-footer .o_step_wizard_back").toHaveCount(0);
        expect(".modal-footer .o_cancel").toHaveCount(1);
        expect(".modal-footer .o_confirm").toHaveCount(0);
    });

    test.tags("desktop");
    test("CA3: Next is refused while a required field of the step is empty", async () => {
        await mountWizard();
        await contains(".modal-footer .o_step_wizard_next").click();
        expect(".o_step_wizard_step:eq(0)").toHaveClass("o_step_current");
        expect(".o_field_widget[name=name]").toHaveClass("o_field_invalid");
        expect(".o_notification").toHaveCount(1);
        expect(".o_notification").toHaveText(/Name/);
        // The required field of the next step is not reported
        expect(".o_notification").not.toHaveText(/Note/);
    });

    test.tags("desktop");
    test("CA4: Next moves on, marks the step done; Back keeps the values", async () => {
        await mountWizard();
        await contains(".o_field_widget[name=name] input").edit("Wizard 1");
        await contains(".modal-footer .o_step_wizard_next").click();
        expect(".o_step_wizard_step:eq(1)").toHaveClass("o_step_current");
        expect(".o_step_wizard_step:eq(0)").toHaveClass("o_step_done");
        expect(".o_step_wizard_step:eq(0) .o_step_wizard_marker .o_step_wizard_check").toHaveCount(1);
        expect(".o_field_widget[name=note]").toHaveCount(1);
        expect(".modal-footer .o_step_wizard_back").toHaveCount(1);
        await contains(".modal-footer .o_step_wizard_back").click();
        expect(".o_step_wizard_step:eq(0)").toHaveClass("o_step_current");
        expect(".o_field_widget[name=name] input").toHaveValue("Wizard 1");
        // A reached step can be opened from the progress bar
        await contains(".o_step_wizard_step:eq(1) .o_step_wizard_marker").click();
        expect(".o_step_wizard_step:eq(1)").toHaveClass("o_step_current");
    });

    test.tags("desktop");
    test("CA5: the Python check of the step is called with the values", async () => {
        let refuse = true;
        onRpc("step.wizard.test", "step_wizard_validate", ({args}) => {
            expect.step(`${args[1]} ${args[2].note}`);
            if (refuse) {
                throw new Error("refused by the step check");
            }
            return true;
        });
        await mountWizard({validate: `step_validate="_step_validate_details"`});
        await contains(".o_field_widget[name=name] input").edit("Wizard 1");
        await contains(".modal-footer .o_step_wizard_next").click();
        await contains(".o_field_widget[name=note] input").edit("ok");
        expect.errors(1);
        await contains(".modal-footer .o_step_wizard_next").click();
        expect.verifyErrors(["refused by the step check"]);
        expect(".o_step_wizard_step:eq(1)").toHaveClass("o_step_current");
        refuse = false;
        await contains(".modal-footer .o_step_wizard_next").click();
        expect(".o_step_wizard_step:eq(2)").toHaveClass("o_step_current");
        expect.verifySteps(["_step_validate_details ok", "_step_validate_details ok"]);
    });

    test.tags("desktop");
    test("CA7: summary lists the values and shows the confirm button", async () => {
        await mountWizard();
        await contains(".o_field_widget[name=name] input").edit("Wizard 1");
        await contains(".modal-footer .o_step_wizard_next").click();
        await contains(".o_field_widget[name=note] input").edit("Some note");
        await contains(".modal-footer .o_step_wizard_next").click();
        expect(".o_step_wizard_summary").toHaveCount(1);
        expect(".o_step_wizard_summary_title").toHaveCount(2);
        expect(".o_step_wizard_summary dt[data-field=code]").toHaveText("Short code");
        expect(".o_step_wizard_summary dd[data-field=name]").toHaveText("Wizard 1");
        expect(".o_step_wizard_summary dd[data-field=kind]").toHaveText("Beta");
        expect(".o_step_wizard_summary dd[data-field=note]").toHaveText("Some note");
        expect(".o_step_wizard_summary dd[data-field=done]").toHaveText("No");
        expect(".modal-footer .o_step_wizard_next").toHaveCount(0);
        expect(".modal-footer .o_confirm").toHaveCount(1);
        expect(".modal-footer .o_cancel").toHaveCount(1);
    });

    test.tags("desktop");
    test("CA8: step_summary=0 shows the confirm button on the last page", async () => {
        await mountWizard({notebook: `step_summary="0"`});
        expect(".o_step_wizard_step").toHaveCount(2);
        await contains(".o_field_widget[name=name] input").edit("Wizard 1");
        await contains(".modal-footer .o_step_wizard_next").click();
        expect(".o_field_widget[name=note]").toHaveCount(1);
        expect(".modal-footer .o_step_wizard_next").toHaveCount(0);
        expect(".modal-footer .o_confirm").toHaveCount(1);
    });

    test.tags("desktop");
    test("CA9: without visible pages the wizard behaves as a plain form", async () => {
        Wizard._records = [{id: 1, name: "W", note: "N", state: "get"}];
        await mountWizard({resId: 1});
        expect(".o_step_wizard").toHaveCount(0);
        expect(".o_result").toHaveCount(1);
        expect(".modal-footer .o_step_wizard_next").toHaveCount(0);
        expect(".modal-footer .o_confirm").toHaveCount(1);
    });
});

describe("StepWizard (mobile)", () => {
    test.tags("mobile");
    test("CA10: compact progress on small screens, Back/Next in the footer", async () => {
        await mountWizard();
        expect(".o_step_wizard_progress").toHaveCount(0);
        expect(".o_step_wizard_progress_small").toBeDisplayed();
        expect(".o_step_wizard_counter").toHaveText("Step 1 of 3");
        expect(".o_step_wizard_small_title").toHaveText("General");
        await contains(".o_field_widget[name=name] input").edit("Wizard 1");
        await contains(".o_step_wizard_next").click();
        expect(".o_step_wizard_counter").toHaveText("Step 2 of 3");
        expect(".o_step_wizard_back").toHaveCount(1);
    });
});
