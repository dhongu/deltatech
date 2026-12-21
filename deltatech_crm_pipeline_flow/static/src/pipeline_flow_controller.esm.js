import {Component, signal, t, useProps} from "@odoo/owl";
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

    props = useProps({
        ...standardViewProps,
        Model: t.function(),
        Renderer: t.function(),
        buttonTemplate: t.string(),
        archInfo: t.object(),
    });

    rootRef = signal.ref();

    setup() {
        // UseModel re-renders the controller whenever the model notifies an update
        this.model = useModel(this.props.Model, {
            resModel: this.props.resModel,
            measure: this.props.state?.measure || this.props.archInfo.measure,
        });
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
