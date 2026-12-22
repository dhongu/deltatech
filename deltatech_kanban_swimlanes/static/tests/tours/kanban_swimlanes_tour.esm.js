import {registry} from "@web/core/registry";

const lane = (name) => `.o_swimlane:has(.o_swimlane_title:contains(${name}))`;
const column = (laneName, title) => `${lane(laneName)} .o_kanban_group:has(.o_column_title:contains(${title}))`;

registry.category("web_tour.tours").add("deltatech_kanban_swimlanes_tour", {
    steps: () => [
        // CA2: the kanban grouped by one field is the standard one
        {trigger: ".o_kanban_renderer:not(:has(.o_swimlane)) .o_kanban_record:contains(Swim C1)"},
        // CA1: Group By > Country, then Address Type draws one lane per country
        {trigger: ".o_searchview_dropdown_toggler", run: "click"},
        {trigger: ".o_group_by_menu .o-dropdown-item:contains(Country)", run: "click"},
        // CA2: one level picked from the menu is still the standard kanban
        {trigger: ".o_kanban_renderer:not(:has(.o_swimlane)) .o_column_title:contains(France)"},
        {trigger: ".o_group_by_menu .o-dropdown-item:contains(Address Type)", run: "click"},
        {trigger: `${column("France", "Contact")} .o_kanban_record:contains(Swim C1)`},
        {trigger: `${column("Romania", "Other")} .o_kanban_record:contains(Swim R2)`},
        {trigger: ".o_searchview_facet:contains(Country):contains(Address Type)"},
        {trigger: ".o_searchview_dropdown_toggler", run: "click"},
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
        // CA6: removing the grouping brings back the standard kanban and the default group-by
        {trigger: ".o_searchview_facet:contains(Country) .o_facet_remove", run: "click"},
        {trigger: ".o_kanban_renderer:not(:has(.o_swimlane)) .o_column_title:contains(Contact)"},
        {trigger: ".o_control_panel:not(:has(.o_searchview_facet))"},
    ],
});
