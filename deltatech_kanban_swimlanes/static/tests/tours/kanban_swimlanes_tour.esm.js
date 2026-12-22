import {registry} from "@web/core/registry";

const lane = (name) => `.o_swimlane:has(.o_swimlane_title:contains(${name}))`;
const column = (laneName, title) => `${lane(laneName)} .o_kanban_group:has(.o_column_title:contains(${title}))`;

registry.category("web_tour.tours").add("deltatech_kanban_swimlanes_tour", {
    steps: () => [
        // CA1: the picker offers the many2one/selection group-bys, not the column field
        {trigger: ".o_kanban_renderer .o_kanban_record:contains(Swim C1)"},
        {trigger: ".o_swimlane_picker", run: "click"},
        {trigger: ".o-dropdown--menu .o_swimlane_option[data-field=country_id]"},
        {trigger: ".o-dropdown--menu:not(:has(.o_swimlane_option[data-field=type]))"},
        {trigger: ".o-dropdown--menu:not(:has(.o_swimlane_option[data-field=create_date]))"},
        // CA2: one lane per country, columns by address type, facet Country > Address Type
        {trigger: ".o_swimlane_option[data-field=country_id]", run: "click"},
        {trigger: `${column("France", "Contact")} .o_kanban_record:contains(Swim C1)`},
        {trigger: `${column("Romania", "Other")} .o_kanban_record:contains(Swim R2)`},
        {trigger: ".o_searchview_facet:contains(Country):contains(Address Type)"},
        // CA3: folding a lane hides its cards, unfolding shows them again
        {trigger: `${lane("Romania")} .o_swimlane_header`, run: "click"},
        {trigger: `.o_swimlane_folded:has(.o_swimlane_title:contains(Romania))`},
        {trigger: `${lane("Romania")}:not(:has(.o_kanban_record))`},
        {trigger: `${lane("Romania")} .o_swimlane_header`, run: "click"},
        {trigger: `${lane("Romania")}:not(.o_swimlane_folded) .o_kanban_record:contains(Swim R1)`},
        // CA4: drag a card to another column of its lane
        {
            trigger: `${column("France", "Contact")} .o_kanban_record:contains(Swim C1)`,
            run: `drag_and_drop (${column("France", "Other")})`,
        },
        {trigger: `${column("France", "Other")} .o_kanban_record:contains(Swim C1)`},
        // CA5: quick create in a lane column presets both values
        {trigger: `${column("Romania", "Contact")} .o_kanban_quick_add`, run: "click"},
        {trigger: `${lane("Romania")} .o_kanban_quick_create input`, run: "edit Swim New"},
        {trigger: `${lane("Romania")} .o_kanban_quick_create .o_kanban_add`, run: "click"},
        {trigger: `${column("Romania", "Contact")} .o_kanban_record:contains(Swim New)`},
        // CA6: "No swimlanes" restores the standard kanban and the default group-by
        {trigger: ".o_swimlane_picker", run: "click"},
        {trigger: ".o-dropdown--menu .o_swimlane_none", run: "click"},
        {trigger: ".o_kanban_renderer:not(:has(.o_swimlane)) .o_kanban_group"},
        {trigger: ".o_control_panel:not(:has(.o_searchview_facet))"},
        // CA7: two levels picked from the standard Group By menu are drawn as swimlanes too
        {trigger: ".o_searchview_dropdown_toggler", run: "click"},
        {trigger: ".o_group_by_menu .o-dropdown-item:contains(Country)", run: "click"},
        {trigger: ".o_group_by_menu .o-dropdown-item:contains(Address Type)", run: "click"},
        {trigger: `${column("France", "Other")} .o_kanban_record:contains(Swim C2)`},
    ],
});
