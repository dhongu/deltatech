import {Component} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";

// Culorile zonelor când valoarea nu le aduce: verde, galben, portocaliu, roșu.
export const DEFAULT_COLORS = ["#0e7a5f", "#f0b72f", "#e8661a", "#c0392b"];

// O etichetă de prag mai la dreapta de atât se aliniază la stânga liniei,
// ca să nu iasă din bară.
const LABEL_FLIP_PCT = 88;

/**
 * Transformă valoarea câmpului în pozițiile de desenat, în procente din scară.
 *
 * Valoarea câmpului (Json):
 *   value       valoarea consumată
 *   thresholds  pragurile, crescător: [{value, label}]
 *   max         capătul scării; implicit cu 20% peste ultimul prag sau peste valoare
 *   colors      culorile zonelor, câte una pentru fiecare zonă dintre praguri (n + 1)
 *   tooltip     textul afișat la hover
 *
 * Aceeași regulă o aplică șablonul QWeb deltatech_widget_threshold_bar.threshold_bar,
 * pentru portal: păstrați-le la fel.
 */
export function computeThresholdBar(data) {
    if (!data || typeof data !== "object") {
        return null;
    }
    const value = Math.max(Number(data.value) || 0, 0);
    const thresholds = (data.thresholds || [])
        .map((t) => ({value: Number(t.value) || 0, label: t.label || ""}))
        .filter((t) => t.value > 0)
        .sort((a, b) => a.value - b.value);
    const last = thresholds.length ? thresholds[thresholds.length - 1].value : 0;
    let max = Number(data.max) || 0;
    if (max <= 0) {
        max = Math.max(last * 1.2, value * 1.05, 1);
    }
    const colors = data.colors && data.colors.length ? data.colors : DEFAULT_COLORS;
    const pct = (amount) => Math.min(Math.max((amount / max) * 100, 0), 100);

    const bounds = [0, ...thresholds.map((t) => t.value), max];
    const zones = [];
    const fills = [];
    for (let i = 0; i < bounds.length - 1; i++) {
        const start = bounds[i];
        const end = Math.max(bounds[i + 1], start);
        const color = colors[Math.min(i, colors.length - 1)];
        zones.push({left: pct(start), width: pct(end) - pct(start), color});
        if (value > start) {
            const stop = i === bounds.length - 2 ? value : Math.min(value, end);
            // Peste ultimul prag, segmentul e hașurat
            const over = thresholds.length > 0 && i === bounds.length - 2;
            fills.push({left: pct(start), width: pct(stop) - pct(start), color, over});
        }
    }
    const ticks = thresholds.map((t, i) => {
        const left = pct(t.value);
        const isLast = i === thresholds.length - 1;
        return {left, label: t.label, end: !isLast || left > LABEL_FLIP_PCT};
    });
    return {
        zones,
        fills,
        ticks,
        tooltip: data.tooltip || "",
        valueNow: value,
        valueMax: max,
    };
}

export class ThresholdBarField extends Component {
    static template = "deltatech_widget_threshold_bar.ThresholdBarField";
    static props = {
        ...standardFieldProps,
        showLabels: {type: Boolean, optional: true},
    };
    static defaultProps = {
        showLabels: true,
    };

    get barData() {
        return computeThresholdBar(this.props.record.data[this.props.name]);
    }

    partStyle(part) {
        return `left: ${part.left.toFixed(2)}%; width: ${part.width.toFixed(2)}%; background-color: ${part.color};`;
    }
}

export const thresholdBarField = {
    component: ThresholdBarField,
    displayName: _t("Threshold Bar"),
    supportedTypes: ["json"],
    supportedOptions: [
        {
            label: _t("Show threshold labels"),
            name: "show_labels",
            type: "boolean",
            default: true,
        },
    ],
    extractProps: ({options}) => ({
        showLabels: options.show_labels !== false,
    }),
};

registry.category("fields").add("threshold_bar", thresholdBarField);
