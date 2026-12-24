import {Component} from "@odoo/owl";
import {DefaultCommandItem} from "@web/core/commands/command_palette";
import {_t} from "@web/core/l10n/translation";
import {registry} from "@web/core/registry";
import {timeAgo} from "./recent_records_menu.esm";

// Shown before anything is typed; the whole history is searched afterwards
const PROPOSALS = 5;

class RecentRecordCommand extends Component {
    static template = "deltatech_recent_records.CommandItem";
    static props = {
        ...DefaultCommandItem.props,
        image: String,
        isAvatar: Boolean,
        info: String,
    };
}

registry.category("command_categories").add("recent_records", {name: _t("Recent records")}, {sequence: 5});

registry.category("command_provider").add("recent_records", {
    async provide(env, options = {}) {
        const recentRecords = env.services.recent_records;
        let records = await recentRecords.load();
        if (!options.searchValue) {
            records = records.filter((record) => record.key !== recentRecords.state.current).slice(0, PROPOSALS);
        }
        return records.map((record) => ({
            Component: RecentRecordCommand,
            action: () => recentRecords.open(record),
            category: "recent_records",
            name: record.name,
            props: {
                image: record.image,
                isAvatar: record.is_avatar,
                info: `${record.model_name} · ${timeAgo(record)}`,
            },
        }));
    },
});
