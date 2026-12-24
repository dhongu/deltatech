import {Component, onMounted, onPatched, onWillDestroy, useComponent, useState} from "@odoo/owl";
import {Notebook} from "@web/core/notebook/notebook";
import {_t} from "@web/core/l10n/translation";
import {evaluateBooleanExpr} from "@web/core/py_js/py";
import {formatX2many} from "@web/views/fields/formatters";
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";

export const SUMMARY_STEP = "__step_wizard_summary__";

/** Renders the component again when the step wizard changes (see StepWizardBus.notify). */
export function useStepWizardListener() {
    const component = useComponent();
    const wizard = component.env.stepWizard;
    if (wizard) {
        wizard.listeners.add(component);
        onWillDestroy(() => wizard.listeners.delete(component));
    }
}

/**
 * Back / Next buttons. Rendered in the dialog footer (and under the steps when the form is
 * not in a dialog); they drive the notebook registered on env.stepWizard.
 */
export class StepWizardButtons extends Component {
    static template = "deltatech_widget_wizard.StepWizardButtons";
    static props = {};

    setup() {
        useStepWizardListener();
    }

    get wizard() {
        return this.env.stepWizard;
    }

    get notebook() {
        const wizard = this.wizard;
        if (!wizard || !wizard.state.ready || !wizard.notebook) {
            return null;
        }
        return wizard.notebook.steps.length ? wizard.notebook : null;
    }

    onBack() {
        const notebook = this.notebook;
        return notebook && notebook.goToStep(notebook.currentIndex - 1);
    }

    onNext() {
        const notebook = this.notebook;
        return notebook && notebook.goToStep(notebook.currentIndex + 1);
    }
}

/**
 * Notebook shown as numbered steps: progress bar, one page at a time, optional summary step.
 */
export class StepWizardNotebook extends Notebook {
    static template = "deltatech_widget_wizard.StepWizardNotebook";
    static components = {StepWizardButtons};

    setup() {
        this.wizard = this.env.stepWizard;
        this.progress = useState({reached: new Set()});
        super.setup();
        this.notification = useService("notification");
        this.orm = useService("orm");
        this.ui = useService("ui");
        this.wizard?.register(this);
        onWillDestroy(() => this.wizard?.unregister(this));
        onMounted(() => this.wizard?.notify());
        onPatched(() => this.wizard?.notify());
    }

    // ------------------------------------------------------------------
    // Steps
    // ------------------------------------------------------------------

    get record() {
        return this.env.model.root;
    }

    get withSummary() {
        return Boolean(this.wizard ? this.wizard.summary : true);
    }

    get steps() {
        const steps = this.navItems.map(([id, page]) => ({
            id,
            title: page.title,
            fieldNames: page.fieldNames || [],
            fieldIds: page.fieldIds || [],
            validate: page.stepValidate,
        }));
        if (steps.length && this.withSummary) {
            steps.push({
                id: SUMMARY_STEP,
                title: _t("Summary"),
                fieldNames: [],
                fieldIds: [],
                summary: true,
            });
        }
        return steps;
    }

    get currentIndex() {
        return Math.max(
            0,
            this.steps.findIndex((step) => step.id === this.state.currentPage)
        );
    }

    get isFirstStep() {
        return this.currentIndex === 0;
    }

    get isLastStep() {
        return this.currentIndex === this.steps.length - 1;
    }

    get isSummary() {
        return this.state.currentPage === SUMMARY_STEP;
    }

    get page() {
        return this.isSummary ? null : super.page;
    }

    get percent() {
        const total = this.steps.length;
        return total ? Math.round(((this.currentIndex + 1) * 100) / total) : 0;
    }

    get stepCounter() {
        return _t("Step %(current)s of %(total)s", {
            current: this.currentIndex + 1,
            total: this.steps.length,
        });
    }

    computeActivePage(defaultPage, activateDefault) {
        if (
            this.state?.currentPage === SUMMARY_STEP &&
            this.withSummary &&
            this.pages.some((page) => page[1].isVisible)
        ) {
            return SUMMARY_STEP;
        }
        return super.computeActivePage(defaultPage, activateDefault);
    }

    isReachable(index) {
        // Steps before the current one were passed; later ones only if reached before
        return index <= this.currentIndex || this.progress.reached.has(this.steps[index]?.id);
    }

    stepClass(index) {
        const current = this.currentIndex;
        return {
            o_step_current: index === current,
            o_step_done: index < current,
            o_step_reachable: index !== current && this.isReachable(index),
        };
    }

    // ------------------------------------------------------------------
    // Navigation
    // ------------------------------------------------------------------

    /**
     * Goes to the step at `index`. Going forward checks every step left behind; going back
     * checks nothing. Returns true when the step changed.
     *
     * @param {Number} index
     * @returns {Promise<Boolean>}
     */
    async goToStep(index) {
        const steps = this.steps;
        const current = this.currentIndex;
        if (index < 0 || index >= steps.length || index === current) {
            return false;
        }
        if (index > current + 1 && !this.isReachable(index)) {
            return false;
        }
        if (this.wizard?.state.busy) {
            return false;
        }
        if (this.wizard) {
            this.wizard.state.busy = true;
            this.wizard.notify();
        }
        try {
            for (let i = current; i < index; i++) {
                let valid = false;
                try {
                    valid = await this.validateStep(steps[i], i);
                } finally {
                    // Stop on the step that failed (also when its Python check raised)
                    if (!valid && i !== current) {
                        await this.activatePage(steps[i].id);
                    }
                }
                if (!valid) {
                    return false;
                }
            }
            await this.activatePage(steps[index].id);
            this.progress.reached.add(steps[index].id);
            return true;
        } finally {
            if (this.wizard) {
                this.wizard.state.busy = false;
                this.wizard.notify();
            }
        }
    }

    /**
     * Client-side check of the required fields of the step, then the optional Python method.
     * Fields of the steps not reached yet are not marked invalid.
     *
     * @param {Object} step
     * @param {Number} index
     * @returns {Promise<Boolean>}
     */
    async validateStep(step, index) {
        if (step.summary) {
            return true;
        }
        const record = this.record;
        await record.checkValidity();
        const allowed = new Set(this.steps.slice(0, index + 1).flatMap((s) => s.fieldNames));
        for (const fieldName in record.activeFields) {
            if (!allowed.has(fieldName) && record.isFieldInvalid(fieldName)) {
                record._resetFieldValidity(fieldName);
            }
        }
        const invalid = [...new Set(step.fieldNames)].filter((name) => record.isFieldInvalid(name));
        if (invalid.length) {
            this.notification.add(invalid.map((name) => this.fieldLabel(name)).join(", "), {
                title: _t("Invalid fields"),
                type: "danger",
            });
            return false;
        }
        if (step.validate) {
            const values = await record.getChanges();
            delete values.id;
            await this.orm.call(
                record.resModel,
                "step_wizard_validate",
                [record.resId ? [record.resId] : [], step.validate, values],
                {context: record.context}
            );
        }
        return true;
    }

    // ------------------------------------------------------------------
    // Summary
    // ------------------------------------------------------------------

    get fieldNodes() {
        return (this.wizard && this.wizard.archInfo.fieldNodes) || {};
    }

    fieldLabel(fieldName) {
        const node = Object.values(this.fieldNodes).find((n) => n.name === fieldName && n.string);
        return (node && node.string) || this.record.fields[fieldName]?.string || fieldName;
    }

    isNodeInvisible(node) {
        const expr = node.invisible;
        if (!expr || expr === "False" || expr === "0") {
            return false;
        }
        if (expr === "True" || expr === "1") {
            return true;
        }
        return evaluateBooleanExpr(expr, this.record.evalContextWithVirtualIds);
    }

    formatValue(node) {
        const record = this.record;
        const field = record.fields[node.name];
        const value = record.data[node.name];
        try {
            switch (field.type) {
                case "boolean":
                    return value ? _t("Yes") : _t("No");
                case "one2many":
                case "many2many": {
                    const names = value.records.map((r) => r.data.display_name).filter(Boolean);
                    return names.length ? names.join(", ") : formatX2many(value);
                }
                case "html": {
                    const div = document.createElement("div");
                    div.innerHTML = value || "";
                    return div.textContent;
                }
                default: {
                    const formatter = registry.category("formatters").get(field.type, null);
                    if (formatter) {
                        return formatter(value, {field, data: record.data});
                    }
                    return value === false || value === undefined ? "" : String(value);
                }
            }
        } catch {
            return value === false || value === undefined ? "" : String(value);
        }
    }

    get summarySections() {
        const nodes = this.fieldNodes;
        return this.steps
            .filter((step) => !step.summary)
            .map((step) => {
                const seen = new Set();
                const items = [];
                for (const id of step.fieldIds) {
                    const node = nodes[id];
                    if (!node || seen.has(node.name) || !this.record.fields[node.name]) {
                        continue;
                    }
                    if (this.isNodeInvisible(node)) {
                        continue;
                    }
                    seen.add(node.name);
                    items.push({
                        id,
                        name: node.name,
                        label: node.string || this.record.fields[node.name].string,
                        value: this.formatValue(node),
                    });
                }
                return {id: step.id, title: step.title, items};
            });
    }
}
