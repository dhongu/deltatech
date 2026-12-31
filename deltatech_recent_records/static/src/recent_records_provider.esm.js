import {Component, t, useProps} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {defaultCommandItemProps} from "@web/core/commands/command_palette";
import {registry} from "@web/core/registry";
import {timeAgo} from "./recent_records_menu.esm";
import {useService} from "@web/core/utils/hooks";

// Shown before anything is typed; the whole history is searched afterwards
const PROPOSALS = 5;

class RecentRecordCommand extends Component {
    static template = "deltatech_recent_records.CommandItem";
    props = useProps({
        ...defaultCommandItemProps,
        image: t.string(),
        isAvatar: t.boolean(),
        info: t.string(),
    });
}

registry.category("command_categories").add("recent_records", {name: _t("Recent records")}, {sequence: 5});

registry.category("command_provider").add("recent_records", {
    async provide(options = {}) {
        const recentRecords = useService("recent_records");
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
