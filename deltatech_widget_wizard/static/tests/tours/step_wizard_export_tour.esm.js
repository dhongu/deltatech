import {registry} from "@web/core/registry";

// CA11: Settings > Translations > Export Translation as a step wizard
registry.category("web_tour.tours").add("deltatech_widget_wizard_export", {
    steps: () => [
        {
            content: "Step 1 is current, the Export button is hidden",
            trigger: ".modal .o_step_wizard_step.o_step_current:contains(Language)",
        },
        {
            trigger: ".modal-footer:not(:has(button[name=act_getfile]))",
        },
        {
            content: "Go to step 2",
            trigger: ".modal-footer .o_step_wizard_next",
            run: "click",
        },
        {
            content: "Export a model",
            trigger: ".modal .o_field_widget[name=export_type] .o_radio_item:contains(Model) input",
            run: "click",
        },
        {
            content: "Next without a model is refused",
            trigger: ".modal .o_field_widget[name=model_id]",
        },
        {
            trigger: ".modal-footer .o_step_wizard_next",
            run: "click",
        },
        {
            trigger: ".modal .o_field_widget[name=model_id].o_field_invalid",
        },
        {
            trigger: ".modal .o_step_wizard_step.o_step_current:contains(What to export)",
        },
        {
            content: "Choose the model",
            trigger: ".modal .o_field_widget[name=model_id] input",
            run: "edit Contact",
        },
        {
            trigger: ".o-autocomplete--dropdown-item:text(Contact)",
            run: "click",
        },
        {
            trigger: ".modal .o_field_widget[name=model_id]:not(.o_field_invalid)",
        },
        {
            content: "Go to the summary",
            trigger: ".modal-footer .o_step_wizard_next",
            run: "click",
        },
        {
            trigger: ".modal .o_step_wizard_summary dd[data-field=export_type]:contains(Model)",
        },
        {
            content: "Export from the summary",
            trigger: ".modal-footer button[name=act_getfile]",
            run: "click",
        },
        {
            content: "The wizard shows its result, without steps",
            trigger: ".modal h2:contains(Export Complete)",
        },
        {
            trigger: ".modal:not(:has(.o_step_wizard)) .modal-footer button.btn-primary",
        },
    ],
});
