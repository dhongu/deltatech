/** @odoo-module **/

import {Component, useState} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {browser} from "@web/core/browser/browser";
import {registry} from "@web/core/registry";
import {standardFieldProps} from "@web/views/fields/standard_field_props";
import {useService} from "@web/core/utils/hooks";

// Ordinea de afișare a contoarelor: întâi ce cere atenție
export const LOG_LEVELS = {
    error: {icon: "🔴", label: _t("Errors")},
    warning: {icon: "🟠", label: _t("Warnings")},
    success: {icon: "✅", label: _t("Success")},
    info: {icon: "🔵", label: _t("Info")},
    debug: {icon: "⚪", label: _t("Debug")},
};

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

export function entryText(entry) {
    return (entry.title || []).map((seg) => seg.text).join("");
}

export class LogViewField extends Component {
    static template = "deltatech_widget_log.LogViewField";
    static props = {...standardFieldProps, coloredText: {type: Boolean, optional: true}};

    setup() {
        this.action = useService("action");
        this.notification = useService("notification");
        this.state = useState({hidden: [], open: []});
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

    levelIcon(level) {
        return LOG_LEVELS[level].icon;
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
                const lines = [`${LOG_LEVELS[e.level].icon} ${entryText(e)}`];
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
    ],
    extractProps: ({options}) => ({coloredText: Boolean(options.colored_text)}),
};

registry.category("fields").add("log_view", logViewField);
