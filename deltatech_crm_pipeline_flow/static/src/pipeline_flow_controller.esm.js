import {Component, useRef} from "@odoo/owl";
import {useBus} from "@web/core/utils/hooks";
import {useModel} from "@web/model/model";
import {useSetupAction} from "@web/search/action_hook";
import {CogMenu} from "@web/search/cog_menu/cog_menu";
import {Layout} from "@web/search/layout";
import {SearchBar} from "@web/search/search_bar/search_bar";
import {useSearchBarToggler} from "@web/search/search_bar/search_bar_toggler";
import {ActionHelper} from "@web/views/action_helper";
import {standardViewProps} from "@web/views/standard_view_props";

export class PipelineFlowController extends Component {
    static template = "deltatech_crm_pipeline_flow.PipelineFlowView";
    static components = {Layout, CogMenu, SearchBar, ActionHelper};
    static props = {
        ...standardViewProps,
        Model: Function,
        Renderer: Function,
        buttonTemplate: String,
        archInfo: Object,
    };

    setup() {
        this.rootRef = useRef("root");
        this.model = useModel(this.props.Model, {
            resModel: this.props.resModel,
            measure: this.props.state?.measure || this.props.archInfo.measure,
        });
        useBus(this.model.bus, "update", () => this.render(true));
        useSetupAction({
            rootRef: this.rootRef,
            getLocalState: () => ({measure: this.model.measure}),
        });
        this.searchBarToggler = useSearchBarToggler();
    }

    get displayNoContent() {
        return !this.model.hasData();
    }

    setMeasure(measure) {
        this.model.setMeasure(measure);
    }
}
