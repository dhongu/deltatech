import {registry} from "@web/core/registry";

const row = (name) => `.o_recent_record:has(.o_recent_record_name:contains(${name}))`;
const inSection = (id, name) => `.o_recent_section_${id} ${row(name)}`;
const TOGGLER = ".o_recent_records_toggler";

const openFromList = (name) => [
    {trigger: `.o_list_view .o_data_cell:contains(${name})`, run: "click"},
    {trigger: `.o_form_view .o_breadcrumb:contains(${name})`},
    {trigger: TOGGLER, run: "click"},
    // CA1: the record on screen is the first one, with its document type
    {trigger: `.o_recent_section:first .o_recent_record:first:contains(${name}):contains(Contact)`},
    {trigger: `${row(name)} .o_recent_record_now`},
    {trigger: TOGGLER, run: "click"},
    {trigger: "body:not(:has(.o_recent_records))"},
];

const backToList = [
    {trigger: ".o_form_view .o_back_button, .o_form_view .breadcrumb-item a", run: "click"},
    {trigger: ".o_list_view"},
];

registry.category("web_tour.tours").add("deltatech_recent_records_tour", {
    steps: () => [
        ...openFromList("Recent Alpha"),
        ...backToList,
        ...openFromList("Recent Company"),
        // CA6: a contact opened in a dialog
        {trigger: ".o_form_view .o_kanban_record:contains(Recent Child)", run: "click"},
        {trigger: ".modal .o_form_view"},
        {trigger: ".modal .btn-close", run: "click"},
        {trigger: "body:not(:has(.modal))"},
        ...backToList,
        ...openFromList("Recent Beta"),
        // CA2: a click opens the record
        {trigger: TOGGLER, run: "click"},
        {trigger: row("Recent Alpha"), run: "click"},
        {trigger: ".o_form_view .o_breadcrumb:contains(Recent Alpha)"},
        // CA3: pin, then clear the rest
        {trigger: TOGGLER, run: "click"},
        {trigger: `${row("Recent Beta")} .o_recent_record_pin`, run: "click"},
        {trigger: inSection("pinned", "Recent Beta")},
        // CA4: Ctrl+K proposes the previous records and searches by name
        {trigger: TOGGLER, run: "click"},
        {trigger: "body", run: "press Control+k"},
        {trigger: ".o_command_palette .o_recent_command:contains(Recent Company)"},
        {trigger: ".o_command_palette:not(:has(.o_recent_command:contains(Recent Alpha)))"},
        {trigger: ".o_command_palette_search input", run: "edit Recent Comp"},
        {trigger: ".o_command.focused .o_recent_command:contains(Recent Company)", run: "click"},
        {trigger: ".o_form_view .o_breadcrumb:contains(Recent Company)"},
        // CA3: clearing keeps the pinned record
        {trigger: TOGGLER, run: "click"},
        {trigger: ".o_recent_records_clear", run: "click"},
        {trigger: `.o_recent_records:not(:has(${row("Recent Alpha")}))`},
        {trigger: inSection("pinned", "Recent Beta")},
    ],
});
