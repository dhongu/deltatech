/* Copyright 2026 Terrabit
 * License OPL-1.
 * Behaviour modelled on the sap.m.RangeSlider / sap.m.Slider controls of OpenUI5; no OpenUI5
 * code is used. */

import {Component, onWillDestroy, proxy, signal, t, useEffect, useProps} from "@odoo/owl";
import {formatFloat, formatInteger} from "@web/views/fields/formatters";
import {_t} from "@web/core/l10n/translation";
import {hasTouch} from "@web/core/browser/feature_detection";
import {registry} from "@web/core/registry";
import {roundDecimals} from "@web/core/utils/numbers";
import {standardFieldProps} from "@web/views/fields/standard_field_props";
import {useService} from "@web/core/utils/hooks";

/** Track used when no limit is given, as in sap.m.RangeSlider. */
export const DEFAULT_MIN = 0;
export const DEFAULT_MAX = 100;
/** PageUp / PageDown move the handle by this many steps. */
export const PAGE_STEPS = 10;

const START = "start";
const END = "end";

export class RangeSliderField extends Component {
    static template = "deltatech_widget_range_slider.RangeSliderField";
    props = useProps({
        ...standardFieldProps,
        endField: t.string().optional(),
        step: t.number().optional(1),
        min: t.number().optional(),
        max: t.number().optional(),
        minField: t.string().optional(),
        maxField: t.string().optional(),
        digits: t.array().optional(),
    });

    trackRef = signal.ref();

    setup() {
        this.ui = useService("ui");
        // Value of the handle being dragged, written to the record on release only.
        this.state = proxy({drag: null});
        this.markedInvalid = false;
        this.onWindowPointerMove = (ev) => this.onPointerMove(ev);
        this.onWindowPointerUp = (ev) => this.endDrag(ev, true);
        this.onWindowPointerCancel = (ev) => this.endDrag(ev, false);
        useEffect(() => this.checkValidity());
        onWillDestroy(() => this.removeWindowListeners());
    }

    // ------------------------------------------------------------------
    // Record values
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

    get isRange() {
        return Boolean(this.props.endField);
    }

    fieldName(handle) {
        return handle === END ? this.props.endField : this.props.name;
    }

    /** The value stored in the record, `false` when empty. */
    recordValue(handle) {
        const value = this.record.data[this.fieldName(handle)];
        return typeof value === "number" ? value : false;
    }

    /** The value shown: the one being dragged, else the record's. */
    value(handle) {
        const drag = this.state.drag;
        if (drag && drag.handle === handle) {
            return drag.value;
        }
        return this.recordValue(handle);
    }

    get startValue() {
        return this.value(START);
    }

    get endValue() {
        return this.value(END);
    }

    // ------------------------------------------------------------------
    // Limits, steps, rounding
    // ------------------------------------------------------------------

    _limitFromField(fieldName) {
        if (!fieldName) {
            return undefined;
        }
        const limit = this.record.data[fieldName];
        return typeof limit === "number" ? limit : undefined;
    }

    /** The stricter of the fixed limit and the limit read from the record; 0 by default. */
    get min() {
        const limits = [this.props.min, this._limitFromField(this.props.minField)].filter((l) => l !== undefined);
        return limits.length ? Math.max(...limits) : DEFAULT_MIN;
    }

    get max() {
        const limits = [this.props.max, this._limitFromField(this.props.maxField)].filter((l) => l !== undefined);
        return limits.length ? Math.min(...limits) : DEFAULT_MAX;
    }

    get limitsConflict() {
        return this.min >= this.max;
    }

    get step() {
        return this.props.step > 0 ? this.props.step : 1;
    }

    /** Number of decimals the values are rounded to. */
    get decimals() {
        if (this.isInteger) {
            return 0;
        }
        const digits = this.props.digits || this.field.digits;
        if (digits && digits.length === 2) {
            return digits[1];
        }
        // No precision on the field: keep as many decimals as the step has.
        const stepText = String(this.step);
        return stepText.includes(".") ? stepText.split(".")[1].length : 0;
    }

    /** Lowest and highest value a handle may take: the track, and the other handle. */
    allowedRange(handle) {
        let low = this.min;
        let high = this.max;
        if (this.isRange && handle === START && this.endValue !== false) {
            high = Math.min(high, this.endValue);
        }
        if (this.isRange && handle === END && this.startValue !== false) {
            low = Math.max(low, this.startValue);
        }
        return [low, high];
    }

    /** Snaps to the step (counted from the minimum) and keeps the value in the allowed range. */
    normalize(handle, value) {
        const steps = Math.round((value - this.min) / this.step);
        let result = roundDecimals(this.min + steps * this.step, this.decimals);
        const [low, high] = this.allowedRange(handle);
        if (result > high) {
            result = high;
        }
        if (result < low) {
            result = low;
        }
        return this.isInteger ? Math.round(result) : result;
    }

    /** Where the handle stands: an empty value sits at the end of the track on its side. */
    position(handle) {
        const value = this.value(handle);
        if (value === false) {
            return handle === END ? this.max : this.min;
        }
        return Math.min(Math.max(value, this.min), this.max);
    }

    percent(handle) {
        if (this.limitsConflict) {
            return handle === END ? 100 : 0;
        }
        return ((this.position(handle) - this.min) / (this.max - this.min)) * 100;
    }

    get fillStyle() {
        const from = this.isRange ? this.percent(START) : 0;
        const to = this.isRange ? this.percent(END) : this.percent(START);
        return `left: ${from}%; width: ${Math.max(to - from, 0)}%;`;
    }

    handleStyle(handle) {
        return `left: ${this.percent(handle)}%;`;
    }

    // ------------------------------------------------------------------
    // Display
    // ------------------------------------------------------------------

    format(value) {
        if (value === false) {
            return "…";
        }
        if (this.isInteger) {
            return formatInteger(value);
        }
        return formatFloat(value, {digits: this.props.digits, field: this.field});
    }

    get formattedInterval() {
        if (!this.isRange) {
            return this.recordValue(START) === false && !this.state.drag ? "" : this.format(this.startValue);
        }
        if (this.startValue === false && this.endValue === false) {
            return "";
        }
        return `${this.format(this.startValue)} – ${this.format(this.endValue)}`;
    }

    get isLarge() {
        return this.ui.isSmall || hasTouch();
    }

    isHandleReadonly(handle) {
        if (this.props.readonly || this.limitsConflict) {
            return true;
        }
        if (handle !== END) {
            return false;
        }
        const name = this.props.endField;
        if (this.record.fields[name]?.readonly) {
            return true;
        }
        return Boolean(this.record.activeFields[name] && this.record._isReadonly(name));
    }

    handleLabel(handle) {
        if (!this.isRange) {
            return this.field.string;
        }
        const label = handle === END ? this.record.fields[this.props.endField]?.string : this.field.string;
        return label || (handle === END ? _t("To") : _t("From"));
    }

    // ------------------------------------------------------------------
    // Validation: from ≤ to
    // ------------------------------------------------------------------

    get isInvalid() {
        const start = this.recordValue(START);
        const end = this.isRange ? this.recordValue(END) : false;
        return start !== false && end !== false && start > end;
    }

    get invalidMessage() {
        return _t("%(from)s must not be greater than %(to)s", {
            from: this.handleLabel(START),
            to: this.handleLabel(END),
        });
    }

    /**
     * Blocks the save while from > to. A record opened as it is (not changed, not new) is not
     * marked: marking makes it dirty, and the user only opened it. The message shows anyway.
     */
    checkValidity() {
        const invalid = this.isInvalid;
        const record = this.record;
        if (invalid && !this.markedInvalid && (record.dirty || record.isNew) && !this.props.readonly) {
            this.markedInvalid = true;
            record.setInvalidField(this.props.name);
        } else if (!invalid && this.markedInvalid) {
            this.markedInvalid = false;
            record.resetFieldValidity(this.props.name);
        }
    }

    // ------------------------------------------------------------------
    // Writing values
    // ------------------------------------------------------------------

    commit(handle, value) {
        if (value === this.recordValue(handle)) {
            return;
        }
        this.record.update({[this.fieldName(handle)]: value});
    }

    // ------------------------------------------------------------------
    // Pointer (mouse, pen, touch)
    // ------------------------------------------------------------------

    valueAt(clientX) {
        const rect = this.trackRef().getBoundingClientRect();
        const ratio = rect.width ? Math.min(Math.max((clientX - rect.left) / rect.width, 0), 1) : 0;
        return this.min + ratio * (this.max - this.min);
    }

    /** The handle a press on the track moves: the nearer one, the free side on a tie. */
    nearestHandle(value) {
        if (!this.isRange) {
            return START;
        }
        const candidates = [START, END].filter((h) => !this.isHandleReadonly(h));
        if (candidates.length < 2) {
            return candidates[0];
        }
        const toStart = Math.abs(value - this.position(START));
        const toEnd = Math.abs(value - this.position(END));
        if (toStart === toEnd) {
            return value < this.position(START) ? START : END;
        }
        return toStart < toEnd ? START : END;
    }

    onTrackPointerDown(ev) {
        if (this.props.readonly || this.limitsConflict || (ev.button !== undefined && ev.button !== 0)) {
            return;
        }
        const raw = this.valueAt(ev.clientX);
        const handleEl = ev.target.closest(".o_range_slider_handle");
        const handle = handleEl ? handleEl.dataset.handle : this.nearestHandle(raw);
        if (!handle || this.isHandleReadonly(handle)) {
            return;
        }
        // No text selection, no scrolling, no keyboard popping up on phones.
        ev.preventDefault();
        this.trackRef().querySelector(`.o_range_slider_handle[data-handle=${handle}]`)?.focus({preventScroll: true});
        this.state.drag = {
            handle,
            value: handleEl ? this.value(handle) : this.normalize(handle, raw),
        };
        window.addEventListener("pointermove", this.onWindowPointerMove);
        window.addEventListener("pointerup", this.onWindowPointerUp);
        window.addEventListener("pointercancel", this.onWindowPointerCancel);
    }

    onPointerMove(ev) {
        const drag = this.state.drag;
        if (!drag) {
            return;
        }
        drag.value = this.normalize(drag.handle, this.valueAt(ev.clientX));
    }

    endDrag(ev, apply) {
        const drag = this.state.drag;
        this.removeWindowListeners();
        if (!drag) {
            return;
        }
        if (apply && ev && typeof ev.clientX === "number") {
            drag.value = this.normalize(drag.handle, this.valueAt(ev.clientX));
        }
        const {handle, value} = drag;
        this.state.drag = null;
        if (apply && value !== false) {
            this.commit(handle, value);
        }
    }

    removeWindowListeners() {
        window.removeEventListener("pointermove", this.onWindowPointerMove);
        window.removeEventListener("pointerup", this.onWindowPointerUp);
        window.removeEventListener("pointercancel", this.onWindowPointerCancel);
    }

    // ------------------------------------------------------------------
    // Keyboard
    // ------------------------------------------------------------------

    onHandleKeydown(ev, handle) {
        if (this.isHandleReadonly(handle)) {
            return;
        }
        const current = this.position(handle);
        const [low, high] = this.allowedRange(handle);
        let next = null;
        switch (ev.key) {
            case "ArrowRight":
            case "ArrowUp":
                next = current + this.step;
                break;
            case "ArrowLeft":
            case "ArrowDown":
                next = current - this.step;
                break;
            case "PageUp":
                next = current + PAGE_STEPS * this.step;
                break;
            case "PageDown":
                next = current - PAGE_STEPS * this.step;
                break;
            case "Home":
                next = low;
                break;
            case "End":
                next = high;
                break;
            default:
                return;
        }
        // The keys belong to the slider: no row change in a list, no page scroll.
        ev.preventDefault();
        ev.stopPropagation();
        this.commit(handle, ev.key === "Home" || ev.key === "End" ? next : this.normalize(handle, next));
    }
}

export const rangeSliderField = {
    component: RangeSliderField,
    displayName: _t("Range Slider"),
    supportedTypes: ["integer", "float"],
    supportedOptions: [
        {
            label: _t("End field"),
            name: "end_field",
            type: "field",
            availableTypes: ["integer", "float"],
            help: _t("The 'to' field of the interval. Without it the slider has a single handle."),
        },
        {label: _t("Minimum"), name: "min", type: "number", default: DEFAULT_MIN},
        {label: _t("Maximum"), name: "max", type: "number", default: DEFAULT_MAX},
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
        {label: _t("Step"), name: "step", type: "number", default: 1},
        {label: _t("Digits"), name: "digits", type: "digits"},
    ],
    isEmpty: (record, fieldName) => record.data[fieldName] === false,
    extractProps: ({attrs, options}) => {
        const digits = attrs.digits ? JSON.parse(attrs.digits) : options.digits;
        const number = (v) => (v === undefined || v === null || v === "" ? undefined : Number(v));
        return {
            endField: options.end_field,
            step: number(options.step) || 1,
            min: number(options.min),
            max: number(options.max),
            minField: options.min_field,
            maxField: options.max_field,
            digits,
        };
    },
    /** The "to" field and the limit fields are loaded even when they are not in the view. */
    fieldDependencies: ({type, attrs, options}) => {
        const deps = [];
        if (options.end_field) {
            // Not read-only, so that the "to" value is saved when it is not in the view.
            deps.push({name: options.end_field, type, readonly: attrs.readonly || false});
        }
        for (const option of ["min_field", "max_field"]) {
            if (options[option]) {
                deps.push({name: options[option], type: "float", readonly: true});
            }
        }
        return deps;
    },
};

registry.category("fields").add("range_slider", rangeSliderField);
