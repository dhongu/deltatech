import {KeepLast} from "@web/core/utils/concurrency";
import {Model} from "@web/model/model";

export class PipelineFlowModel extends Model {
    setup(params) {
        this.resModel = params.resModel;
        this.measure = params.measure;
        this.data = null;
        this.keepLast = new KeepLast();
    }

    async load(searchParams) {
        this.domain = searchParams.domain;
        this.data = await this.keepLast.add(
            this.orm.call(this.resModel, "get_pipeline_flow", [], {
                domain: searchParams.domain,
                context: searchParams.context,
            })
        );
        this.notify();
    }

    setMeasure(measure) {
        this.measure = measure;
        this.notify();
    }

    hasData() {
        return Boolean(this.data && this.data.totals.count);
    }
}
