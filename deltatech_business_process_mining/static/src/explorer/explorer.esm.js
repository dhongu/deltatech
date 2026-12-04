/* ©  2026 Terrabit
 * See README.rst file on addons root folder for license details */

import {Component, onWillStart, proxy, usePlugin, useProps} from "@odoo/owl";
import {_t} from "@web/core/l10n/translation";
import {loadJS} from "@web/core/assets";
import {registry} from "@web/core/registry";
import {useService} from "@web/core/utils/hooks";
import {ActionPlugin, standardActionServiceProps} from "@web/webclient/actions/action_plugin";

const DAGRE_URL = "/deltatech_business_process_mining/static/lib/dagre/dagre.min.js";
const NODE_W = 190;
const NODE_H = 42;

export function formatDuration(seconds) {
    const value = Number(seconds) || 0;
    if (value < 3600) {
        return `${Math.round(value / 60)} min`;
    }
    if (value < 86400) {
        return `${(value / 3600).toFixed(1)} h`;
    }
    return `${(value / 86400).toFixed(1)} d`;
}

export function formatDays(days) {
    return formatDuration((Number(days) || 0) * 86400);
}

/** SVG path through the dagre points, rounded with quadratic curves at the bends. */
function smoothPath(pts) {
    if (!pts.length) {
        return "";
    }
    const f = (n) => n.toFixed(1);
    let d = `M${f(pts[0].x)},${f(pts[0].y)}`;
    for (let i = 1; i < pts.length - 1; i++) {
        const mx = (pts[i].x + pts[i + 1].x) / 2;
        const my = (pts[i].y + pts[i + 1].y) / 2;
        d += ` Q${f(pts[i].x)},${f(pts[i].y)} ${f(mx)},${f(my)}`;
    }
    const last = pts[pts.length - 1];
    return `${d} L${f(last.x)},${f(last.y)}`;
}

/** Green (fast) → red (slow) for a ratio in [0, 1]. */
function speedColor(ratio) {
    const r = Math.max(0, Math.min(1, ratio || 0));
    const hue = Math.round(130 - 130 * r);
    return `hsl(${hue}, 60%, 42%)`;
}

export class ProcessMiningExplorer extends Component {
    static template = "deltatech_business_process_mining.Explorer";
    props = useProps({...standardActionServiceProps});

    setup() {
        this.orm = useService("orm");
        this.action = usePlugin(ActionPlugin);
        const ctx = (this.props.action && this.props.action.context) || {};
        this.state = proxy({
            tab: "map",
            mapMode: "frequency",
            topPct: 100,
            loading: true,
            data: null,
            filters: {
                process_id: ctx.default_process_id || false,
                date_from: "",
                date_to: "",
                state: "all",
                sla_only: false,
                variant_id: false,
                attributes: {},
            },
        });
        onWillStart(async () => {
            await loadJS(DAGRE_URL);
            await this.load();
        });
    }

    async load() {
        this.state.loading = true;
        const data = await this.orm.call("business.process", "get_mining_explorer_data", [], {
            filters: this.state.filters,
        });
        if (data.process && !this.state.filters.process_id) {
            this.state.filters.process_id = data.process.id;
        }
        this.state.data = data;
        this.state.loading = false;
    }

    // ---------------------------------------------------------------- filters
    async onProcessChange(ev) {
        this.state.filters.process_id = Number(ev.target.value) || false;
        this.state.filters.attributes = {};
        this.state.filters.variant_id = false;
        await this.load();
    }

    async onFilterChange(name, ev) {
        const target = ev.target;
        this.state.filters[name] = target.type === "checkbox" ? target.checked : target.value;
        await this.load();
    }

    async onAttributeChange(attr, ev, bound) {
        const attributes = {...this.state.filters.attributes};
        if (attr.type === "numeric") {
            const range = [...(attributes[attr.id] || ["", ""])];
            range[bound] = ev.target.value;
            attributes[attr.id] = range;
        } else if (ev.target.value) {
            attributes[attr.id] = ev.target.value;
        } else {
            delete attributes[attr.id];
        }
        this.state.filters.attributes = attributes;
        await this.load();
    }

    async resetFilters() {
        Object.assign(this.state.filters, {
            date_from: "",
            date_to: "",
            state: "all",
            sla_only: false,
            variant_id: false,
            attributes: {},
        });
        await this.load();
    }

    async selectVariant(variant) {
        this.state.filters.variant_id = this.state.filters.variant_id === variant.id ? false : variant.id;
        this.state.tab = "map";
        await this.load();
    }

    /** Tab labels go through _t: string literals inside a template expression are not translated. */
    get tabs() {
        return [
            ["map", _t("Process Map")],
            ["variants", _t("Variants")],
            ["bottlenecks", _t("Bottlenecks")],
            ["conformance", _t("Conformance")],
            ["sla", _t("SLA")],
            ["trend", _t("Trend")],
        ];
    }

    setTab(tab) {
        this.state.tab = tab;
    }

    setMapMode(mode) {
        this.state.mapMode = mode;
    }

    // ---------------------------------------------------------------- drill-down
    openCases(extraDomain, name) {
        const domain = [...(this.state.data.domain || []), ...(extraDomain || [])];
        this.action.doAction({
            type: "ir.actions.act_window",
            name: name || _t("Cases"),
            res_model: "business.process.case",
            views: [
                [false, "list"],
                [false, "form"],
            ],
            domain,
            target: "current",
        });
    }

    openCase(caseId) {
        this.action.doAction({
            type: "ir.actions.act_window",
            res_model: "business.process.case",
            res_id: caseId,
            views: [[false, "form"]],
            target: "current",
        });
    }

    openDeviationType(type) {
        this.openCases([[type.field, "=", true]], type.name);
    }

    openDeviation(dev) {
        this.openCases([["deviation", "ilike", dev.name]], dev.name);
    }

    openSla(sla) {
        this.openCases(
            [
                [
                    "sla_line_ids",
                    "any",
                    [
                        ["sla_id", "=", sla.id],
                        ["breached", "=", true],
                    ],
                ],
            ],
            sla.name
        );
    }

    // ---------------------------------------------------------------- helpers
    get data() {
        return this.state.data || {};
    }

    get kpi() {
        return this.data.kpi || {};
    }

    get nodeNames() {
        const names = {};
        for (const node of (this.data.map && this.data.map.nodes) || []) {
            names[node.id] = node.name;
        }
        return names;
    }

    transitionName(item) {
        const names = this.nodeNames;
        return `${names[item.source] || "?"} → ${names[item.target] || "?"}`;
    }

    formatDuration(seconds) {
        return formatDuration(seconds);
    }

    formatDays(days) {
        return formatDays(days);
    }

    attrValue(attr, bound) {
        const value = this.state.filters.attributes[attr.id];
        if (attr.type === "numeric") {
            return (value && value[bound]) || "";
        }
        return value || "";
    }

    // ---------------------------------------------------------------- map
    get visibleEdges() {
        const edges = [...((this.data.map && this.data.map.edges) || [])].sort((a, b) => b.count - a.count);
        const keep = Math.max(1, Math.ceil((edges.length * this.state.topPct) / 100));
        return edges.slice(0, keep);
    }

    get mapLayout() {
        const map = this.data.map;
        if (!map || !map.nodes.length || !window.dagre) {
            return null;
        }
        const edges = this.visibleEdges;
        const used = new Set();
        for (const edge of edges) {
            used.add(edge.source);
            used.add(edge.target);
        }
        for (const s of map.starts) {
            used.add(s.target);
        }
        const g = new window.dagre.graphlib.Graph({multigraph: false});
        g.setGraph({rankdir: "TB", nodesep: 40, ranksep: 46, marginx: 20, marginy: 20});
        g.setDefaultEdgeLabel(() => ({}));
        g.setNode("__start", {width: 36, height: 36});
        g.setNode("__end", {width: 36, height: 36});
        const nodes = map.nodes.filter((n) => used.has(n.id));
        for (const node of nodes) {
            g.setNode(node.id, {width: NODE_W, height: NODE_H});
        }
        const all = this.graphEdges(map, edges, new Set(nodes.map((n) => n.id)));
        for (const edge of all) {
            g.setEdge(edge.source, edge.target, {label: String(edge.count), width: 40, height: 16});
        }
        window.dagre.layout(g);
        const maxCount = Math.max(1, ...all.map((e) => e.count));
        const medians = all.filter((e) => e.kind === "edge").map((e) => e.median);
        const maxMedian = Math.max(1, ...medians);
        const loops = {};
        for (const edge of edges) {
            if (edge.source === edge.target) {
                loops[edge.source] = edge;
            }
        }
        const outEdges = all.map((edge, index) => {
            const info = g.edge(edge.source, edge.target);
            const pts = info.points || [];
            const d = smoothPath(pts);
            const mid = pts[Math.floor(pts.length / 2)] || {x: 0, y: 0};
            const label = this.edgeLabel(edge);
            return {
                key: `${edge.source}-${edge.target}-${index}`,
                d,
                lx: info.x || mid.x,
                ly: info.y || mid.y,
                label,
                width: (1 + (5 * edge.count) / maxCount).toFixed(1),
                color: edge.kind === "edge" ? speedColor(edge.median / maxMedian) : "#8a8a8a",
            };
        });
        const outNodes = nodes.map((node) => {
            const pos = g.node(node.id);
            const loop = loops[node.id];
            return {
                ...node,
                x: pos.x - NODE_W / 2,
                y: pos.y - NODE_H / 2,
                cx: pos.x,
                cy: pos.y,
                loopLabel: this.loopLabel(loop),
            };
        });
        const graph = g.graph();
        const start = g.node("__start");
        const end = g.node("__end");
        return {
            width: Math.max(graph.width || 0, 300),
            height: Math.max(graph.height || 0, 200),
            nodes: outNodes,
            edges: outEdges,
            start,
            end,
        };
    }

    /** Start → first activity, visible transitions (no self loops), last activity → End. */
    graphEdges(map, edges, nodeIds) {
        const starts = map.starts
            .filter((s) => nodeIds.has(s.target))
            .map((s) => ({source: "__start", target: s.target, count: s.count, median: 0, kind: "start"}));
        const middle = edges.filter((edge) => edge.source !== edge.target).map((edge) => ({...edge, kind: "edge"}));
        const ends = map.ends
            .filter((e) => nodeIds.has(e.source))
            .map((e) => ({source: e.source, target: "__end", count: e.count, median: 0, kind: "end"}));
        return [...starts, ...middle, ...ends];
    }

    edgeLabel(edge) {
        if (this.state.mapMode === "duration" && edge.kind === "edge") {
            return formatDuration(edge.median);
        }
        return String(edge.count);
    }

    loopLabel(loop) {
        if (!loop) {
            return "";
        }
        return this.state.mapMode === "duration" ? formatDuration(loop.median) : `↻ ${loop.count}`;
    }

    onTopPct(ev) {
        this.state.topPct = Number(ev.target.value) || 1;
    }

    // ---------------------------------------------------------------- charts
    get trendChart() {
        const rows = this.data.trend || [];
        if (!rows.length) {
            return null;
        }
        const W = 760;
        const H = 240;
        const pad = 36;
        const maxMed = Math.max(1, ...rows.map((r) => r.median_days));
        const maxCnt = Math.max(1, ...rows.map((r) => r.closed));
        const step = (W - 2 * pad) / rows.length;
        const bars = rows.map((r, i) => {
            const h = ((H - 2 * pad) * r.closed) / maxCnt;
            return {
                key: r.week,
                x: pad + i * step + step * 0.15,
                y: H - pad - h,
                w: step * 0.7,
                h,
                label: r.week.slice(5),
                lx: pad + i * step + step / 2,
            };
        });
        const points = rows
            .map((r, i) => {
                const x = pad + i * step + step / 2;
                const y = H - pad - ((H - 2 * pad) * r.median_days) / maxMed;
                return `${x.toFixed(1)},${y.toFixed(1)}`;
            })
            .join(" ");
        return {W, H, pad, bars, points, maxMed: maxMed.toFixed(1), maxCnt};
    }

    get slaChart() {
        const rows = (this.data.sla && this.data.sla.weeks) || [];
        if (!rows.length) {
            return null;
        }
        const W = 380;
        const H = 200;
        const pad = 28;
        const max = Math.max(1, ...rows.map((r) => r.breached + r.within));
        const step = (W - 2 * pad) / rows.length;
        return {
            W,
            H,
            pad,
            max,
            bars: rows.map((r, i) => {
                const hb = ((H - 2 * pad) * r.breached) / max;
                const hw = ((H - 2 * pad) * r.within) / max;
                return {
                    key: r.week,
                    x: pad + i * step + step * 0.15,
                    w: step * 0.7,
                    yw: H - pad - hw,
                    hw,
                    yb: H - pad - hw - hb,
                    hb,
                };
            }),
        };
    }
}

registry.category("actions").add("deltatech_business_process_mining.explorer", ProcessMiningExplorer);
