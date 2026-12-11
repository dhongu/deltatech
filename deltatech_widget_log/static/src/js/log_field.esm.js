import {Component, proxy, signal, t, useProps} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {browser} from "@web/core/browser/browser";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";
import {useService} from "@web/core/utils/hooks";

// Ordinea de afișare a contoarelor: întâi ce cere atenție
export const LOG_LEVELS = {
    error: {label: _t("Errors")},
    warning: {label: _t("Warnings")},
    success: {label: _t("Success")},
    info: {label: _t("Info")},
    debug: {label: _t("Debug")},
};

// "circles" and "symbols" are emoji (they also go in the copied text); "fa" is drawn with
// the Odoo UI icon font and follows the theme, so the copied text falls back to "circles"
export const ICON_SETS = {
    circles: {error: "🔴", warning: "🟠", success: "🟢", info: "🔵", debug: "⚪"},
    symbols: {error: "❌", warning: "⚠️", success: "✅", info: "ℹ️", debug: "🐞"},
    // Odoo UI icons (the "oi" font replaced FontAwesome in Odoo 20): [data-icon, color class]
    fa: {
        error: ["cancel", "text-danger"],
        warning: ["warning", "text-warning"],
        success: ["check_circle", "text-success"],
        info: ["info", "text-info"],
        debug: ["bug_report", "text-muted"],
    },
};
export const DEFAULT_ICON_SET = "circles";
const LENGTH_RE = /^\d+(\.\d+)?(px|rem|em|vh|%)$/;

const SEGMENT_CLASS = {
    strong: "fw-bold",
    muted: "text-muted",
    code: "font-monospace",
    doc: "o_log_doc badge text-bg-primary",
    error: "text-danger",
    warning: "text-warning",
    success: "text-success",
    info: "text-info",
    debug: "text-muted",
};

export function normalizeLog(value) {
    if (!value) {
        return [];
    }
    const entries = Array.isArray(value) ? value : value.entries;
    return Array.isArray(entries) ? entries : [];
}

// Only a plain CSS length is accepted, so an option cannot inject other styles
export function maxHeightStyle(value) {
    const height = (value || "").trim();
    return LENGTH_RE.test(height) ? `max-height: ${height}; overflow-y: auto;` : "";
}

export function entryText(entry) {
    return (entry.title || []).map((seg) => seg.text).join("");
}

export class LogViewField extends Component {
    static template = "deltatech_widget_log.LogViewField";
    props = useProps({
        ...standardFieldProps,
        coloredText: t.boolean().optional(),
        iconSet: t.string().optional(),
        maxHeight: t.string().optional(),
    });
    body = signal.ref();

    setup() {
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = proxy({hidden: [], open: []});
    }

    get bodyStyle() {
        return maxHeightStyle(this.props.maxHeight);
    }

    get allEntries() {
        return normalizeLog(this.props.record.data[this.props.name]).map((entry, index) => ({
            ...entry,
            index,
            level: LOG_LEVELS[entry.level] ? entry.level : "info",
        }));
    }

    get counters() {
        const all = this.allEntries;
        return Object.entries(LOG_LEVELS)
            .map(([level, def]) => ({
                level,
                ...def,
                icon: this.levelIcon(level),
                count: all.filter((e) => e.level === level).length,
                active: !this.state.hidden.includes(level),
            }))
            .filter((c) => c.count);
    }

    get groups() {
        const groups = [];
        for (const entry of this.allEntries) {
            if (this.state.hidden.includes(entry.level)) {
                continue;
            }
            const name = entry.group || "";
            let group = groups.find((g) => g.name === name);
            if (!group) {
                group = {name, entries: []};
                groups.push(group);
            }
            group.entries.push(entry);
        }
        return groups;
    }

    get iconSet() {
        return ICON_SETS[this.props.iconSet] ? this.props.iconSet : DEFAULT_ICON_SET;
    }

    get isFaSet() {
        return this.iconSet === "fa";
    }

    levelIcon(level) {
        const icon = ICON_SETS[this.iconSet][level];
        return this.isFaSet ? icon[0] : icon;
    }

    levelIconClass(level) {
        return this.isFaSet ? ICON_SETS.fa[level][1] : "";
    }

    levelLabel(level) {
        return LOG_LEVELS[level].label;
    }

    segmentClass(seg) {
        return SEGMENT_CLASS[seg.style] || "";
    }

    isLink(seg) {
        return Boolean(seg.model && seg.res_id);
    }

    isOpen(entry) {
        return this.state.open.includes(entry.index);
    }

    toggleLevel(level) {
        const i = this.state.hidden.indexOf(level);
        if (i >= 0) {
            this.state.hidden.splice(i, 1);
        } else {
            this.state.hidden.push(level);
        }
        // The filtered list is another list: start it from the top
        const body = this.body();
        if (body) {
            body.scrollTop = 0;
        }
    }

    toggleOpen(entry) {
        const i = this.state.open.indexOf(entry.index);
        if (i >= 0) {
            this.state.open.splice(i, 1);
        } else {
            this.state.open.push(entry.index);
        }
    }

    openRecord(seg) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: seg.model,
            res_id: seg.res_id,
            views: [[false, "form"]],
            target: "current",
        });
    }

    get plainText() {
        return this.allEntries
            .map((e) => {
                const lines = [`${ICON_SETS[this.isFaSet ? DEFAULT_ICON_SET : this.iconSet][e.level]} ${entryText(e)}`];
                if (e.details) {
                    lines.push(...e.details.split("\n").map((l) => `    ${l}`));
                }
                return lines.join("\n");
            })
            .join("\n");
    }

    async copy() {
        await browser.navigator.clipboard.writeText(this.plainText);
        this.notification.add(_t("Log copied to clipboard"), {type: "success"});
    }
}

export const logViewField = {
    component: LogViewField,
    displayName: _t("Log"),
    supportedTypes: ["json"],
    supportedOptions: [
        {
            label: _t("Colored text"),
            name: "colored_text",
            type: "boolean",
            help: _t("Color the whole message with the color of its level"),
        },
        {
            label: _t("Icon set"),
            name: "icon_set",
            type: "selection",
            choices: [
                {label: _t("Circles"), value: "circles"},
                {label: _t("Symbols"), value: "symbols"},
                {label: _t("Icon font"), value: "fa"},
            ],
            default: DEFAULT_ICON_SET,
        },
        {
            label: _t("Maximum height"),
            name: "max_height",
            type: "string",
            help: _t("Scroll the messages when the log is taller, e.g. 400px or 50vh"),
        },
    ],
    extractProps: ({options}) => ({
        coloredText: Boolean(options.colored_text),
        iconSet: options.icon_set,
        maxHeight: options.max_height,
    }),
};

registry.category("fields").add("log_view", logViewField);
