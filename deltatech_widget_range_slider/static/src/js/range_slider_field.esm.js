/* Copyright 2026 Terrabit
 * License OPL-1.
 * Behaviour modelled on the sap.m.RangeSlider / sap.m.Slider controls of OpenUI5; no OpenUI5
 * code is used. */

import {Component, onWillDestroy, useEffect, useRef, useState} from "@odoo/owl";
import {formatFloat, formatInteger} from "@web/views/fields/formatters";
import {parseFloat, parseInteger} from "@web/views/fields/parsers";
import {_t} from "@web/core/l10n/translation";
import {evaluateBooleanExpr} from "@web/core/py_js/py";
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
/** Tick marks are at least this many pixels apart, as in sap.m.ResponsiveScale. */
export const MIN_TICK_SPACING = 8;
/** Width used for the scale before the track is measured. */
export const DEFAULT_TRACK_WIDTH = 200;
/** Approximate width of one character of a tick label, in pixels, and the gap between labels. */
const LABEL_CHAR_WIDTH = 7;
const LABEL_GAP = 16;

/**
 * The smallest divisor of `count` that is at least `from`, so that the marks split the track
 * evenly. When there is none close by (a large prime count), `from` itself: the last interval
 * is then shorter.
 */
export function evenDivisor(count, from) {
    const start = Math.max(1, Math.ceil(from));
    for (let k = start; k <= count && k <= start * 2; k++) {
        if (count % k === 0) {
            return k;
        }
    }
    return Math.min(start, count);
}

/**
 * The fields the widget depends on are merged with their nodes in the view: `readonly` and
 * `invisible` with AND. A plain `readonly: false` would therefore erase the view's `readonly`.
 * The two markers below keep it, and leave the record's own behaviour (what is saved, edited
 * in mass or copied) as with a `false` modifier.
 */
/** Always false; it stays alone on a field which is not in the view. */
const NOT_IN_VIEW = "False and 'range_slider_dependency'";
/** False for the record, true only when the widget evaluates it: the view's `readonly` shows. */
const PROBE_KEY = "range_slider_probe";
const PROBE = `context.get('${PROBE_KEY}')`;

function isOnlyDependency(invisible) {
    return !invisible.replaceAll(NOT_IN_VIEW, "").replace(/\band\b|[()\s]/g, "");
}

const START = "start";
const END = "end";

export class RangeSliderField extends Component {
    static template = "deltatech_widget_range_slider.RangeSliderField";
    static props = {
        ...standardFieldProps,
        endField: {type: String, optional: true},
        step: {type: Number, optional: true},
        min: {type: Number, optional: true},
        max: {type: Number, optional: true},
        minField: {type: String, optional: true},
        maxField: {type: String, optional: true},
        digits: {type: Array, optional: true},
        showTooltip: {type: Boolean, optional: true},
        editableTooltip: {type: Boolean, optional: true},
        tickmarks: {type: Boolean, optional: true},
        tickmarksLabels: {type: Number, optional: true},
        unit: {type: String, optional: true},
    };
    static defaultProps = {
        step: 1,
        showTooltip: false,
        editableTooltip: false,
        tickmarks: false,
    };

    setup() {
        this.trackRef = useRef("track");
        this.ui = useService("ui");
        // Value of the handle being dragged, written to the record on release only.
        // `width`: the track's width in pixels, for the scale.
        this.state = useState({drag: null, width: 0});
        this.markedInvalid = false;
        this.onWindowPointerMove = (ev) => this.onPointerMove(ev);
        this.onWindowPointerUp = (ev) => this.endDrag(ev, true);
        this.onWindowPointerCancel = (ev) => this.endDrag(ev, false);
        useEffect(() => this.checkValidity());
        // The scale thins out its labels when the track is narrow: follow its width.
        useEffect(
            (trackEl, tickmarks) => {
                if (!trackEl || !tickmarks) {
                    return;
                }
                const measure = () => {
                    this.state.width = trackEl.clientWidth;
                };
                measure();
                const observer = new ResizeObserver(measure);
                observer.observe(trackEl);
                return () => observer.disconnect();
            },
            () => [this.trackRef.el, this.props.tickmarks]
        );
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

    /** The number alone, as typed in the tooltip input and shown on the scale. */
    formatNumber(value) {
        if (value === false) {
            return "";
        }
        if (this.isInteger) {
            return formatInteger(value);
        }
        return formatFloat(value, {digits: this.props.digits, field: this.field});
    }

    /** The number with its unit ("25%", "12.5 °C"). */
    format(value) {
        if (value === false) {
            return "…";
        }
        const text = this.formatNumber(value);
        const unit = this.props.unit;
        if (!unit) {
            return text;
        }
        return unit === "%" ? `${text}${unit}` : `${text} ${unit}`;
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
        return this.isReadonlyInView(name);
    }

    /** `readonly` of the field's own node in the view, which may depend on the record. */
    isReadonlyInView(fieldName) {
        const activeField = this.record.activeFields[fieldName];
        if (!activeField || isOnlyDependency(activeField.invisible)) {
            return false;
        }
        const evalContext = this.record.evalContextWithVirtualIds;
        return evaluateBooleanExpr(activeField.readonly, {
            ...evalContext,
            context: {...evalContext.context, [PROBE_KEY]: true},
        });
    }

    handleLabel(handle) {
        if (!this.isRange) {
            return this.field.string;
        }
        const label = handle === END ? this.record.fields[this.props.endField]?.string : this.field.string;
        return label || (handle === END ? _t("To") : _t("From"));
    }

    // ------------------------------------------------------------------
    // Tooltips (sap.m.Slider showAdvancedTooltip / inputsAsTooltips)
    // ------------------------------------------------------------------

    get showTooltip() {
        return this.props.showTooltip || this.props.editableTooltip;
    }

    isTooltipEditable(handle) {
        return this.props.editableTooltip && !this.isHandleReadonly(handle);
    }

    /** Size of the tooltip input, in characters: room for the longest value. */
    get tooltipInputSize() {
        const lengths = [this.min, this.max].map((v) => this.formatNumber(v).length);
        return Math.max(...lengths, 2);
    }

    /** Reads a typed value; `null` when it is empty or not a number. */
    parseTyped(text) {
        let clean = (text || "").trim();
        if (this.props.unit && clean.endsWith(this.props.unit)) {
            clean = clean.slice(0, -this.props.unit.length).trim();
        }
        if (!clean) {
            return null;
        }
        try {
            return this.isInteger ? parseInteger(clean) : parseFloat(clean, {digits: this.props.digits});
        } catch {
            return null;
        }
    }

    /**
     * Applies the value typed in a tooltip: snapped to the step and kept within the track and
     * the other handle, so from ≤ to still holds. A value that is not a number is dropped.
     */
    applyTyped(handle, inputEl) {
        if (!this.isTooltipEditable(handle) || inputEl.value === this.formatNumber(this.value(handle))) {
            // Nothing typed (e.g. Tab through the input): a stored value that is off the step
            // or outside the track is left as it is, and the record does not become dirty.
            return;
        }
        const typed = this.parseTyped(inputEl.value);
        if (typed === null) {
            inputEl.value = this.formatNumber(this.value(handle));
            return;
        }
        const value = this.normalize(handle, typed);
        inputEl.value = this.formatNumber(value);
        this.commit(handle, value);
    }

    onTooltipKeydown(ev, handle) {
        if (ev.key === "Tab") {
            return;
        }
        // The keys belong to the input: no row change in a list, no form shortcut.
        ev.stopPropagation();
        if (ev.key === "Enter") {
            ev.preventDefault();
            this.applyTyped(handle, ev.target);
        } else if (ev.key === "Escape") {
            ev.preventDefault();
            ev.target.value = this.formatNumber(this.value(handle));
            this.handleEl(handle)?.focus();
        }
    }

    handleEl(handle) {
        return this.trackRef.el?.querySelector(`.o_range_slider_handle[data-handle=${handle}]`);
    }

    // ------------------------------------------------------------------
    // Scale: tick marks and labels (sap.m.ResponsiveScale)
    // ------------------------------------------------------------------

    percentOf(value) {
        return ((value - this.min) / (this.max - this.min)) * 100;
    }

    /** Rounds a scale value to the field's precision. */
    roundScale(value) {
        const rounded = roundDecimals(value, this.decimals);
        return this.isInteger ? Math.round(rounded) : rounded;
    }

    /**
     * The tick marks and their labels. One mark per step while they stay `MIN_TICK_SPACING`
     * pixels apart, else one every few steps; the marks always split the track evenly when
     * they can. Labels sit on marks and are thinned out so that they do not overlap, unless
     * their number is given (`tickmarks_labels`).
     */
    get scale() {
        if (!this.props.tickmarks || this.limitsConflict) {
            return null;
        }
        const range = this.max - this.min;
        const steps = Math.max(1, Math.round(range / this.step));
        const width = this.state.width || DEFAULT_TRACK_WIDTH;
        const every = evenDivisor(steps, steps / Math.max(1, Math.floor(width / MIN_TICK_SPACING)));
        const intervals = Math.ceil(steps / every);
        const ticks = [];
        for (let i = 0; i <= intervals; i++) {
            const value = i === intervals ? this.max : this.roundScale(this.min + i * every * this.step);
            ticks.push({value, percent: this.percentOf(value)});
        }
        const labels = this.scaleLabels(ticks, width);
        return {
            ticks,
            labels: labels.map((value) => ({value, percent: this.percentOf(value), text: this.formatNumber(value)})),
        };
    }

    /** Values of the scale labels: `tickmarks_labels` evenly spaced, else marks thinned out. */
    scaleLabels(ticks, width) {
        const wanted = this.props.tickmarksLabels;
        if (wanted >= 2) {
            const range = this.max - this.min;
            const values = [];
            for (let j = 0; j < wanted; j++) {
                values.push(j === wanted - 1 ? this.max : this.roundScale(this.min + (j * range) / (wanted - 1)));
            }
            return [...new Set(values)];
        }
        const intervals = ticks.length - 1;
        const longest = Math.max(...[this.min, this.max].map((v) => this.formatNumber(v).length));
        const maxLabelIntervals = Math.max(1, Math.floor(width / (longest * LABEL_CHAR_WIDTH + LABEL_GAP)));
        const labelEvery = evenDivisor(intervals, intervals / maxLabelIntervals);
        const values = ticks.filter((tick, i) => i % labelEvery === 0 || i === intervals).map((tick) => tick.value);
        if (intervals % labelEvery) {
            // The last interval is shorter: drop the label that would touch the maximum.
            values.splice(-2, 1);
        }
        return values;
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
        const rect = this.trackRef.el.getBoundingClientRect();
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
        if (ev.target.closest(".o_range_slider_tooltip")) {
            // A click in the tooltip (its input) does not move a handle.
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
        this.handleEl(handle)?.focus({preventScroll: true});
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

    /** As in sap.m.Slider: F2 on a handle moves the focus to its tooltip input. */
    focusTooltipInput(ev, handle) {
        if (!this.isTooltipEditable(handle)) {
            return;
        }
        ev.preventDefault();
        ev.stopPropagation();
        const input = this.trackRef.el.querySelector(`.o_range_slider_tooltip[data-handle=${handle}] input`);
        input?.focus();
        input?.select();
    }

    onHandleKeydown(ev, handle) {
        if (this.isHandleReadonly(handle)) {
            return;
        }
        if (ev.key === "F2") {
            this.focusTooltipInput(ev, handle);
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
        {
            label: _t("Show tooltip"),
            name: "show_tooltip",
            type: "boolean",
            help: _t("Shows the value above the handle while it is hovered, focused or dragged."),
        },
        {
            label: _t("Editable tooltip"),
            name: "editable_tooltip",
            type: "boolean",
            help: _t("The tooltip is an input: type a value and press Enter."),
        },
        {label: _t("Tick marks"), name: "tickmarks", type: "boolean"},
        {
            label: _t("Number of tick labels"),
            name: "tickmarks_labels",
            type: "number",
            help: _t("Without it the labels are thinned out to the width of the field."),
        },
        {
            label: _t("Unit"),
            name: "unit",
            type: "string",
            help: _t("Shown after the values, e.g. %."),
        },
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
            showTooltip: Boolean(options.show_tooltip),
            editableTooltip: Boolean(options.editable_tooltip || options.inputs_as_tooltips),
            tickmarks: Boolean(options.tickmarks),
            tickmarksLabels: number(options.tickmarks_labels),
            unit: options.unit || undefined,
        };
    },
    /** The "to" field and the limit fields are loaded even when they are not in the view. */
    fieldDependencies: ({type, attrs, options}) => {
        const deps = [];
        if (options.end_field) {
            // Read-only only with the widget's field, so that the "to" value is saved when it
            // is not in the view.
            const readonly = attrs.readonly ? `(${attrs.readonly}) or ${PROBE}` : PROBE;
            deps.push({name: options.end_field, type, readonly, invisible: NOT_IN_VIEW});
        }
        for (const option of ["min_field", "max_field"]) {
            if (options[option]) {
                // The limit may be the "to" field of another slider: not a node of the view.
                deps.push({name: options[option], type: "float", readonly: true, invisible: NOT_IN_VIEW});
            }
        }
        return deps;
    },
};

registry.category("fields").add("range_slider", rangeSliderField);
