import {registry} from "@web/core/registry";
import {PipelineFlowController} from "./pipeline_flow_controller.esm";
import {PipelineFlowModel} from "./pipeline_flow_model.esm";
import {PipelineFlowRenderer} from "./pipeline_flow_renderer.esm";

export class PipelineFlowArchParser {
    parse(xmlDoc) {
        const measure = xmlDoc.getAttribute("measure");
        return {
            measure: measure === "value" ? "value" : "count",
            title: xmlDoc.getAttribute("string") || "",
        };
    }
}

export const pipelineFlowView = {
    type: "pipeline_flow",
    ArchParser: PipelineFlowArchParser,
    Controller: PipelineFlowController,
    Model: PipelineFlowModel,
    Renderer: PipelineFlowRenderer,
    buttonTemplate: "deltatech_crm_pipeline_flow.PipelineFlowButtons",
    searchMenuTypes: ["filter", "favorite"],

    props: (genericProps, view) => {
        const {ArchParser, Model, Renderer, buttonTemplate} = view;
        return {
            ...genericProps,
            archInfo: new ArchParser().parse(genericProps.arch),
            buttonTemplate: genericProps.buttonTemplate || buttonTemplate,
            Model,
            Renderer,
        };
    },
};

registry.category("views").add("pipeline_flow", pipelineFlowView);
