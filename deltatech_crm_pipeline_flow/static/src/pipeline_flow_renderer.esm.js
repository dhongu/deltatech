import {Component, onMounted, onWillUnmount, useRef, useState} from "@odoo/owl";
import {formatCurrency} from "@web/core/currency";
import {_t} from "@web/core/l10n/translation";
import {useService} from "@web/core/utils/hooks";
import {formatInteger, formatPercentage} from "@web/views/fields/formatters";
import {computeLayout, minimumWidth, NODE_WIDTH} from "./pipeline_flow_layout.esm";

let nextInstanceId = 1;

export class PipelineFlowRenderer extends Component {
    static template = "deltatech_crm_pipeline_flow.PipelineFlowRenderer";
    static props = {model: Object};

    setup() {
        this.action = useService("action");
        this.instanceId = nextInstanceId++;
        this.NODE_WIDTH = NODE_WIDTH;
        this.containerRef = useRef("container");
        this.state = useState({width: 0, hover: null, tooltip: null});
        onMounted(() => {
            this.resizeObserver = new ResizeObserver((entries) => {
                this.state.width = Math.floor(entries[0].contentRect.width);
            });
            this.resizeObserver.observe(this.containerRef.el);
        });
        onWillUnmount(() => this.resizeObserver?.disconnect());
    }

    get data() {
        return this.props.model.data;
    }

    get measure() {
        return this.props.model.measure;
    }

    getLayout() {
        const width = Math.max(this.state.width || 0, minimumWidth(this.data));
        const height = Math.max(420, Math.min(680, window.innerHeight - 290));
        return computeLayout(this.data, this.measure, {width, height});
    }

    get kpis() {
        const t = this.data.totals;
        const byValue = this.measure === "value";
        const share = (count, value) => {
            const [part, whole] = byValue ? [value, t.value] : [count, t.count];
            return formatPercentage(whole ? part / whole : 0, {digits: [16, 0]});
        };
        return [
            {key: "total", label: _t("Opportunities"), count: t.count, value: t.value, icon: "fa-filter", share: ""},
            {
                key: "won",
                label: _t("Won"),
                count: t.won_count,
                value: t.won_value,
                icon: "fa-trophy",
                share: share(t.won_count, t.won_value),
            },
            {
                key: "lost",
                label: _t("Lost"),
                count: t.lost_count,
                value: t.lost_value,
                icon: "fa-tint",
                share: share(t.lost_count, t.lost_value),
            },
            {
                key: "open",
                label: _t("Still open"),
                count: t.open_count,
                value: t.open_value,
                icon: "fa-hourglass-half",
                share: share(t.open_count, t.open_value),
            },
        ];
    }

    gradientId(link) {
        return `o_pipeline_flow_${this.instanceId}_${link.index}`;
    }

    formatCount(count) {
        return formatInteger(count);
    }

    formatValue(value, short = true) {
        return formatCurrency(value, this.data.currency_id, {humanReadable: short});
    }

    formatMeasure(value) {
        return this.measure === "value" ? this.formatValue(value) : this.formatCount(value);
    }

    formatShare(share) {
        return formatPercentage(share, {digits: [16, 0]});
    }

    isDimmed(item) {
        const hover = this.state.hover;
        if (!hover) {
            return false;
        }
        if (hover.type === "link") {
            return hover.key !== item.key;
        }
        return item.source !== hover.id && item.target !== hover.id;
    }

    isNodeDimmed(node) {
        const hover = this.state.hover;
        if (!hover) {
            return false;
        }
        if (hover.type === "node") {
            return hover.id !== node.id;
        }
        return hover.source !== node.id && hover.target !== node.id;
    }

    nodeLabelLines(node) {
        const lines = [`${this.formatMeasure(node.v)} · ${this.formatShare(node.share)}`];
        if (node.open_count) {
            lines.push(_t("%s still open", this.formatCount(node.open_count)));
        }
        return lines;
    }

    _tooltipPosition(ev) {
        // Keep the tooltip inside the canvas, which clips its overflow
        const el = this.containerRef.el;
        const rect = el.getBoundingClientRect();
        const x = ev.clientX - rect.left + el.scrollLeft;
        const y = ev.clientY - rect.top;
        return {
            x: Math.min(x, el.scrollLeft + rect.width - 240),
            y: y + 140 > rect.height ? Math.max(y - 140, 0) : y,
        };
    }

    onLinkEnter(link, ev) {
        this.state.hover = {type: "link", key: link.key, source: link.source, target: link.target};
        this.onLinkMove(link, ev);
    }

    onLinkMove(link, ev) {
        const title = `${link.sourceNode.name} → ${link.targetNode.name}`;
        const lines = [
            _t("%s opportunities", this.formatCount(link.count)),
            this.formatValue(link.value, false),
            _t("%s of %s", this.formatShare(link.share), link.sourceNode.name),
        ];
        if (link.backward) {
            lines.push(_t("Moved back"));
        }
        this.state.tooltip = {...this._tooltipPosition(ev), title, lines, color: link.targetNode.color};
    }

    onNodeEnter(node, ev) {
        this.state.hover = {type: "node", id: node.id};
        const lines = [
            _t("%s opportunities", this.formatCount(node.lead_ids.length)),
            _t("%s of all opportunities", this.formatShare(node.share)),
        ];
        if (node.open_count) {
            lines.push(
                _t("%s still open here (%s)", this.formatCount(node.open_count), this.formatValue(node.open_value))
            );
        }
        this.state.tooltip = {...this._tooltipPosition(ev), title: node.name, lines, color: node.color};
    }

    onLeave() {
        this.state.hover = null;
        this.state.tooltip = null;
    }

    openLeads(title, leadIds) {
        this.action.doAction({
            type: "ir.actions.act_window",
            name: title,
            res_model: this.props.model.resModel,
            views: [
                [false, "list"],
                [false, "kanban"],
                [false, "form"],
            ],
            domain: [["id", "in", leadIds]],
            context: {active_test: false},
        });
    }

    onLinkClick(link) {
        this.openLeads(`${link.sourceNode.name} → ${link.targetNode.name}`, link.lead_ids);
    }

    onNodeClick(node) {
        this.openLeads(node.name, node.lead_ids);
    }
}
