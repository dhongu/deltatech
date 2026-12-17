/* Copyright 2026 Terrabit
 * License OPL-1.
 * Behaviour modelled on the sap.m.StepInput control of OpenUI5; no OpenUI5 code is used. */

import {Component, onWillDestroy, useRef} from "@odoo/owl";
import {formatFloat, formatInteger} from "@web/views/fields/formatters";
import {parseFloat, parseInteger} from "@web/views/fields/parsers";
import {_t} from "@web/core/l10n/translation";
import {Operation} from "@web/model/relational_model/operation";
import {hasTouch} from "@web/core/browser/feature_detection";
import {registry} from "@web/core/registry";
import {roundDecimals} from "@web/core/utils/numbers";
import {standardFieldProps} from "@web/views/fields/standard_field_props";
import {useInputField} from "@web/views/fields/input_field_hook";
import {useNumpadDecimal} from "@web/views/fields/numpad_decimal_hook";
import {useService} from "@web/core/utils/hooks";

/** Delay before a held button starts repeating, then the repeat interval (ms). */
export const REPEAT_DELAY = 400;
export const REPEAT_INTERVAL = 100;

export class StepInputField extends Component {
    static template = "deltatech_widget_step_input.StepInputField";
    static props = {
        ...standardFieldProps,
        step: {type: Number, optional: true},
        min: {type: Number, optional: true},
        max: {type: Number, optional: true},
        minField: {type: String, optional: true},
        maxField: {type: String, optional: true},
        digits: {type: Array, optional: true},
        uomField: {type: String, optional: true},
        placeholder: {type: String, optional: true},
    };
    static defaultProps = {step: 1};

    setup() {
        // Odoo 19: useNumpadDecimal reads the `numpadDecimal` ref; the input uses it too.
        this.inputRef = useRef("numpadDecimal");
        this.ui = useService("ui");
        this.repeatTimer = null;
        this.pendingStep = null;
        // Set while the user types in the input, until the value is committed.
        this.isTyping = false;
        useInputField({
            getValue: () => this.formattedValue,
            ref: this.inputRef,
            parse: (v) => this.parse(v),
        });
        useNumpadDecimal();
        this.onWindowPointerUp = () => this.stopRepeat();
        onWillDestroy(() => this.stopRepeat());
    }

    // ------------------------------------------------------------------
    // Value, bounds, formatting
    // ------------------------------------------------------------------

    get record() {
        return this.props.record;
    }

    get field() {
        return this.record.fields[this.props.name];
    }

    get isInteger() {
        return this.field.type === "integer";
    }

    get value() {
        return this.record.data[this.props.name];
    }

    /**
     * The value the next step starts from: the record updates asynchronously, so a step sent
     * but not yet in the record (quick successive presses) is taken into account.
     */
    get currentValue() {
        const pending = this.pendingStep;
        if (pending && this.value === pending.from) {
            return pending.value;
        }
        this.pendingStep = null;
        return this.value;
    }

    /** Number of decimals used to round the stepped value. */
    get decimals() {
        if (this.isInteger) {
            return 0;
        }
        const digits = this.props.digits || this.field.digits;
        if (digits && digits.length === 2) {
            return digits[1];
        }
        // No precision on the field: keep as many decimals as the step has.
        const stepText = String(this.props.step);
        return stepText.includes(".") ? stepText.split(".")[1].length : 0;
    }

    _boundFromField(fieldName) {
        if (!fieldName) {
            return undefined;
        }
        const bound = this.record.data[fieldName];
        return typeof bound === "number" ? bound : undefined;
    }

    /** The stricter of the fixed bound and the bound read from the record. */
    get min() {
        const bounds = [this.props.min, this._boundFromField(this.props.minField)].filter((b) => b !== undefined);
        return bounds.length ? Math.max(...bounds) : undefined;
    }

    get max() {
        const bounds = [this.props.max, this._boundFromField(this.props.maxField)].filter((b) => b !== undefined);
        return bounds.length ? Math.min(...bounds) : undefined;
    }

    get boundsConflict() {
        return this.min !== undefined && this.max !== undefined && this.min > this.max;
    }

    canMove(direction, value = this.value) {
        if (this.boundsConflict) {
            return false;
        }
        if (value === false) {
            return true;
        }
        return direction > 0 ? this.max === undefined || value < this.max : this.min === undefined || value > this.min;
    }

    get canDecrease() {
        return this.canMove(-1);
    }

    get canIncrease() {
        return this.canMove(1);
    }

    clamp(value) {
        if (typeof value !== "number" || this.boundsConflict) {
            return value;
        }
        if (this.min !== undefined && value < this.min) {
            return this.min;
        }
        if (this.max !== undefined && value > this.max) {
            return this.max;
        }
        return value;
    }

    parse(text) {
        let value = this.isInteger
            ? parseInteger(text, {allowOperation: true})
            : parseFloat(text, {allowOperation: true});
        if (value instanceof Operation) {
            value = value.compute(this.value || 0);
        }
        if (typeof value === "number" && this.isInteger) {
            value = Math.round(value);
        }
        return this.clamp(value);
    }

    parseSafe(text) {
        try {
            return this.parse(text);
        } catch {
            return undefined;
        }
    }

    get formattedValue() {
        if (this.isInteger) {
            return formatInteger(this.value);
        }
        return formatFloat(this.value, {
            digits: this.props.digits,
            field: this.field,
        });
    }

    get uomName() {
        const fieldName = this.props.uomField;
        if (!fieldName) {
            return "";
        }
        const uom = this.record.data[fieldName];
        return (uom && uom.display_name) || "";
    }

    get isLarge() {
        return this.ui.isSmall || hasTouch();
    }

    // ------------------------------------------------------------------
    // Stepping
    // ------------------------------------------------------------------

    get step() {
        return this.props.step || 1;
    }

    /**
     * Value set by the first press on an empty field. A value already outside the bounds is
     * brought back by clamp() to the bound it moves towards.
     */
    firstValue(direction) {
        const hasMin = this.min !== undefined;
        if (direction > 0) {
            return hasMin ? Math.max(this.min, this.step) : this.step;
        }
        return hasMin ? this.min : -this.step;
    }

    /**
     * Applies one step in the given direction (+1 / -1) to `base` (the record value by default).
     * The record is updated asynchronously, so the caller keeps the returned value as the base
     * of the next step (press and hold, value typed but not yet committed).
     * @returns {number|null} the new value, or null when nothing changed
     */
    stepBy(direction, base = this.currentValue) {
        if (this.props.readonly || !this.canMove(direction, base)) {
            return null;
        }
        const value =
            typeof base === "number"
                ? this.clamp(roundDecimals(base + direction * this.step, this.decimals))
                : this.firstValue(direction);
        this.pendingStep = {from: this.value, value};
        this.record.update({[this.props.name]: value});
        return value;
    }

    /**
     * Commits a value still being typed, so the step applies to it.
     * @returns {number|undefined} the typed value, when there was one
     */
    commitTypedValue() {
        const input = this.inputRef.el;
        if (!input || !this.isTyping) {
            return undefined;
        }
        this.isTyping = false;
        const typed = this.parseSafe(input.value);
        input.dispatchEvent(new Event("change"));
        return typeof typed === "number" ? typed : undefined;
    }

    /** One step from a button or a key, starting from the typed value if any. */
    stepOnce(direction) {
        const typed = this.commitTypedValue();
        return typed === undefined ? this.stepBy(direction) : this.stepBy(direction, typed);
    }

    startRepeat(direction, from) {
        this.stopRepeat();
        let current = from;
        window.addEventListener("pointerup", this.onWindowPointerUp);
        window.addEventListener("pointercancel", this.onWindowPointerUp);
        this.repeatTimer = setTimeout(() => {
            this.repeatTimer = setInterval(() => {
                const next = this.stepBy(direction, current);
                if (next === null || !this.canMove(direction, next)) {
                    this.stopRepeat();
                }
                if (next !== null) {
                    current = next;
                }
            }, REPEAT_INTERVAL);
        }, REPEAT_DELAY);
    }

    stopRepeat() {
        if (this.repeatTimer) {
            clearTimeout(this.repeatTimer);
            clearInterval(this.repeatTimer);
            this.repeatTimer = null;
        }
        window.removeEventListener("pointerup", this.onWindowPointerUp);
        window.removeEventListener("pointercancel", this.onWindowPointerUp);
    }

    // ------------------------------------------------------------------
    // Handlers
    // ------------------------------------------------------------------

    /** A press around the input (a disabled button, the gap) keeps the focus, so the buttons stay. */
    onWidgetPointerDown(ev) {
        if (ev.target !== this.inputRef.el) {
            ev.preventDefault();
        }
    }

    onButtonPointerDown(ev, direction) {
        if (ev.button !== undefined && ev.button !== 0) {
            return;
        }
        // Keep the focus where it is (no keyboard popping up on phones).
        ev.preventDefault();
        const value = this.stepOnce(direction);
        if (value !== null && this.canMove(direction, value)) {
            this.startRepeat(direction, value);
        }
    }

    onButtonClick(ev, direction) {
        // Pointer presses are handled on pointerdown; only keyboard activation (detail 0) here.
        if (ev.detail === 0) {
            this.stepOnce(direction);
        }
    }

    onInputKeydown(ev) {
        if (ev.key === "PageUp" || ev.key === "PageDown") {
            ev.preventDefault();
            ev.stopPropagation();
            this.stepOnce(ev.key === "PageUp" ? 1 : -1);
        }
    }
}

export const stepInputField = {
    component: StepInputField,
    displayName: _t("Step Input"),
    supportedTypes: ["integer", "float"],
    supportedOptions: [
        {label: _t("Step"), name: "step", type: "number", default: 1},
        {label: _t("Minimum"), name: "min", type: "number"},
        {label: _t("Maximum"), name: "max", type: "number"},
        {
            label: _t("Minimum field"),
            name: "min_field",
            type: "field",
            availableTypes: ["integer", "float"],
        },
        {
            label: _t("Maximum field"),
            name: "max_field",
            type: "field",
            availableTypes: ["integer", "float"],
        },
        {label: _t("Digits"), name: "digits", type: "digits"},
        {
            label: _t("Unit of measure field"),
            name: "uom_field",
            type: "field",
            availableTypes: ["many2one"],
        },
    ],
    isEmpty: (record, fieldName) => record.data[fieldName] === false,
    extractProps: ({attrs, options, placeholder}) => {
        const digits = attrs.digits ? JSON.parse(attrs.digits) : options.digits;
        const number = (v) => (v === undefined || v === null || v === "" ? undefined : Number(v));
        return {
            step: number(options.step) || 1,
            min: number(options.min),
            max: number(options.max),
            minField: options.min_field,
            maxField: options.max_field,
            digits,
            uomField: options.uom_field,
            placeholder,
        };
    },
};

registry.category("fields").add("step_input", stepInputField);
