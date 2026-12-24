import {Component, useState} from "@odoo/owl";
import {Dropdown} from "@web/core/dropdown/dropdown";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {useCommand} from "@web/core/commands/command_hook";
import {useDropdownState} from "@web/core/dropdown/dropdown_hooks";
import {useService} from "@web/core/utils/hooks";
import {user} from "@web/core/user";

const {DateTime} = luxon;
const MENU_SIZE = 20;

export function timeAgo(record) {
    const minutes = -record.lastVisit.diffNow("minutes").minutes;
    return minutes < 1 ? _t("just now") : record.lastVisit.setLocale(user.lang).toRelative();
}

export class RecentRecordsMenu extends Component {
    static template = "deltatech_recent_records.Menu";
    static components = {Dropdown};
    static props = {};

    setup() {
        this.recentRecords = useService("recent_records");
        this.state = useState(this.recentRecords.state);
        this.dropdown = useDropdownState();
        this.timeAgo = timeAgo;
        useCommand(_t("Recent records"), () => this.openMenu(), {
            hotkey: "alt+shift+h",
            global: true,
        });
    }

    async openMenu() {
        await this.recentRecords.load();
        this.dropdown.open();
    }

    get sections() {
        const pinned = this.state.records
            .filter((record) => record.pin_date)
            .sort((a, b) => a.pin_date.localeCompare(b.pin_date));
        const today = DateTime.now().startOf("day");
        const yesterday = today.minus({days: 1});
        const sections = [
            {id: "pinned", title: _t("Pinned"), records: pinned},
            {id: "today", title: _t("Today"), records: []},
            {id: "yesterday", title: _t("Yesterday"), records: []},
            {id: "earlier", title: _t("Earlier"), records: []},
        ];
        for (const record of this.state.records.filter((rec) => !rec.pin_date).slice(0, MENU_SIZE)) {
            if (record.lastVisit >= today) {
                sections[1].records.push(record);
            } else if (record.lastVisit >= yesterday) {
                sections[2].records.push(record);
            } else {
                sections[3].records.push(record);
            }
        }
        return sections.filter((section) => section.records.length);
    }

    pinTitle(record) {
        return record.pin_date ? _t("Unpin") : _t("Pin");
    }

    get canClear() {
        return this.state.records.some((record) => !record.pin_date);
    }

    async openRecord(record, newWindow) {
        this.dropdown.close();
        await this.recentRecords.open(record, newWindow);
    }
}

registry.category("systray").add("deltatech_recent_records.Menu", {Component: RecentRecordsMenu}, {sequence: 18});
