// Step wizard view: a form view (js_class="step_wizard") whose first notebook is shown as
// numbered steps, with Back / Next buttons and an optional summary step.
// The behaviour follows the sap.m.Wizard control of OpenUI5 (Apache 2.0); no UI5 code is used.
import {getTag, createElement} from "@web/core/utils/xml";
import {FormCompiler} from "@web/views/form/form_compiler";
import {FormController} from "@web/views/form/form_controller";
import {FormRenderer} from "@web/views/form/form_renderer";
import {StepWizardButtons, StepWizardNotebook, useStepWizardListener} from "./step_wizard_notebook.esm";
import {exprToBoolean} from "@web/core/utils/strings";
import {formView} from "@web/views/form/form_view";
import {getModifier} from "@web/views/view_compiler";
import {reactive, useSubEnv} from "@odoo/owl";
import {registry} from "@web/core/registry";
import {toStringExpression} from "@web/views/utils";

/**
 * Shared between the form body (where the notebook lives) and the dialog footer (rendered by a
 * second renderer): the footer reads it to show Back / Next and to hide the confirm buttons
 * until the last step.
 */
export class StepWizardBus {
    constructor({archInfo, summary}) {
        this.archInfo = archInfo;
        this.summary = summary;
        this.notebook = null;
        this.state = reactive({ready: false, busy: false});
        // Odoo 19 (Owl 2): the footer renderer and the buttons do not observe the notebook,
        // so they are rendered again when the step, the readiness or the busy flag change.
        this.listeners = new Set();
        this.notifiedKey = null;
    }

    register(notebook) {
        this.notebook = notebook;
        this.state.ready = true;
        // Notified once the notebook is mounted
    }

    unregister(notebook) {
        if (this.notebook === notebook) {
            this.notebook = null;
            this.state.ready = false;
            this.notify();
        }
    }

    notify() {
        const notebook = this.notebook;
        const key = JSON.stringify([
            this.state.ready,
            this.state.busy,
            notebook ? notebook.currentIndex : -1,
            notebook ? notebook.steps.length : 0,
        ]);
        if (key === this.notifiedKey) {
            return;
        }
        this.notifiedKey = key;
        for (const component of this.listeners) {
            component.render();
        }
    }

    get active() {
        return Boolean(this.state.ready && this.notebook && this.notebook.steps.length);
    }

    /**
     * The original footer buttons (except special="cancel") are shown only on the last step,
     * or always when there are no steps (e.g. the wizard moved to its result state).
     *
     * @returns {Boolean}
     */
    showFooterButtons() {
        return !this.active || this.notebook.isLastStep;
    }
}

export class StepWizardCompiler extends FormCompiler {
    setup() {
        super.setup();
        this.stepNotebookCompiled = false;
    }

    /**
     * The first notebook becomes the steps. Each page slot also gets the ids of its fields
     * (for the summary) and the optional step_validate method name.
     *
     * @param {Element} el
     * @param {Record<string, any>} params
     * @returns {Element}
     */
    compileNotebook(el, params) {
        if (this.stepNotebookCompiled) {
            return super.compileNotebook(el, params);
        }
        this.stepNotebookCompiled = true;
        // Same filter as FormCompiler.compileNotebook, to pair the page nodes with the slots
        const pages = [...el.children].filter((child) => {
            if (getTag(child, true) !== "page") {
                return false;
            }
            const invisible = getModifier(child, "invisible");
            return params.compileInvisibleNodes || !(invisible === "True" || invisible === "1");
        });
        const notebook = super.compileNotebook(el, params);
        const stepNotebook = createElement("StepWizardNotebook");
        for (const attr of notebook.attributes) {
            stepNotebook.setAttribute(attr.name, attr.value);
        }
        const slots = [...notebook.children];
        slots.forEach((slot, index) => {
            const page = pages[index];
            if (!page) {
                return;
            }
            const fieldIds = [...page.querySelectorAll("field")]
                .filter((field) => !field.parentElement.closest("field") && field.closest("page") === page)
                .map((field) => field.getAttribute("field_id"))
                .filter(Boolean);
            slot.setAttribute("fieldIds", JSON.stringify(fieldIds));
            const method = page.getAttribute("step_validate");
            if (method) {
                slot.setAttribute("stepValidate", toStringExpression(method));
            }
        });
        stepNotebook.append(...notebook.childNodes);
        return stepNotebook;
    }

    /**
     * Adds Back / Next to the footer; the original buttons, except special="cancel", are shown
     * only on the last step.
     *
     * @param {Element} el
     * @param {Record<string, any>} params
     * @returns {Element}
     */
    compileFooter(el, params) {
        const footer = createElement("t");
        const replace = el.getAttribute("replace");
        if (replace && !exprToBoolean(replace)) {
            footer.append(
                createElement("t", {
                    "t-call": "web.DefaultButtonsSlot",
                    "t-call-context": "{ props: __comp__.props }",
                })
            );
        }
        footer.append(createElement("StepWizardButtons"));
        for (const child of el.childNodes) {
            const compiled = this.compileNode(child, params);
            if (!compiled) {
                continue;
            }
            const isCancel =
                child.nodeType === Node.ELEMENT_NODE &&
                getTag(child, true) === "button" &&
                child.getAttribute("special") === "cancel";
            if (child.nodeType === Node.ELEMENT_NODE && !isCancel) {
                const wrapper = createElement("t", {
                    "t-if": "!__comp__.env.stepWizard or __comp__.env.stepWizard.showFooterButtons()",
                });
                wrapper.append(compiled);
                footer.append(wrapper);
            } else {
                footer.append(compiled);
            }
        }
        return footer;
    }
}

export class StepWizardRenderer extends FormRenderer {
    static components = {...FormRenderer.components, StepWizardNotebook, StepWizardButtons};

    setup() {
        super.setup();
        useStepWizardListener();
    }
}

export class StepWizardController extends FormController {
    setup() {
        super.setup();
        const notebook = this.archInfo.xmlDoc.querySelector("notebook:not(field notebook)");
        this.stepWizard = new StepWizardBus({
            archInfo: this.archInfo,
            summary: !notebook || exprToBoolean(notebook.getAttribute("step_summary") || "1"),
        });
        useSubEnv({stepWizard: this.stepWizard});
    }
}

export const stepWizardView = {
    ...formView,
    Controller: StepWizardController,
    Renderer: StepWizardRenderer,
    Compiler: StepWizardCompiler,
};

registry.category("views").add("step_wizard", stepWizardView);
