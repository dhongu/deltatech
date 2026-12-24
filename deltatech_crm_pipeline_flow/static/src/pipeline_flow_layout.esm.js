/**
 * Pure geometry of the pipeline flow Sankey: no DOM, no OWL, so it stays easy to reason about.
 *
 * Columns: 0 = "Created", 1..n = open stages by sequence, last = won stage(s) on top and "Lost"
 * at the bottom. Forward links are ribbons whose width is proportional to the measure; backward
 * links (a stage moved back) are dashed arcs drawn above the nodes.
 */

export const NODE_WIDTH = 14;
const NODE_GAP = 28;
const MIN_NODE_HEIGHT = 3;
const MIN_LINK_WIDTH = 1;
const STAGE_COLORS = ["#5b6cff", "#8b5cf6", "#3fb6e8", "#2ec4b6", "#f4a259", "#e76fac", "#7f8cff", "#14b8a6"];
const KIND_COLORS = {source: "#8f98ad", won: "#22b07d", lost: "#e5534b"};

function sum(items, key) {
    return items.reduce((total, item) => total + item[key], 0);
}

function kindOrder(node) {
    return node.kind === "lost" ? 1 : 0;
}

function buildGraph(data, measure) {
    const nodes = data.nodes.map((node) => ({...node, inLinks: [], outLinks: []}));
    const byId = Object.fromEntries(nodes.map((node) => [node.id, node]));
    let stageIndex = 0;
    for (const node of nodes) {
        node.color = node.kind === "stage" ? STAGE_COLORS[stageIndex++ % STAGE_COLORS.length] : KIND_COLORS[node.kind];
    }
    const links = data.links
        .map((link, index) => ({
            ...link,
            key: `${link.source}>${link.target}`,
            index,
            v: measure === "value" ? link.value : link.count,
            sourceNode: byId[link.source],
            targetNode: byId[link.target],
        }))
        .filter((link) => link.v > 0 && link.sourceNode && link.targetNode);
    const forward = links.filter((link) => !link.backward);
    const backward = links.filter((link) => link.backward);
    for (const link of forward) {
        link.sourceNode.outLinks.push(link);
        link.targetNode.inLinks.push(link);
    }
    for (const node of nodes) {
        node.v = Math.max(sum(node.inLinks, "v"), sum(node.outLinks, "v"));
    }
    return {nodes, forward, backward, total: byId.created ? byId.created.v : 0};
}

function groupColumns(nodes) {
    const columnCount = Math.max(...nodes.map((node) => node.column)) + 1;
    const columns = Array.from({length: columnCount}, () => []);
    for (const node of nodes) {
        columns[node.column].push(node);
    }
    for (const column of columns) {
        column.sort((a, b) => kindOrder(a) - kindOrder(b) || a.sequence - b.sequence);
    }
    return columns;
}

function computeScale(columns, innerHeight) {
    let scale = Infinity;
    for (const column of columns) {
        const columnValue = sum(column, "v");
        if (columnValue > 0) {
            scale = Math.min(scale, (innerHeight - (column.length - 1) * NODE_GAP) / columnValue);
        }
    }
    return isFinite(scale) ? scale : 0;
}

function placeNodes(columns, {pad, step, scale, height, total}) {
    for (const [columnIndex, column] of columns.entries()) {
        let y = pad.top;
        for (const node of column) {
            node.x = pad.left + columnIndex * step;
            node.h = Math.max(node.v * scale, MIN_NODE_HEIGHT);
            if (node.kind === "lost") {
                node.y = height - pad.bottom - node.h;
            } else {
                node.y = y;
                y += node.h + NODE_GAP;
            }
            node.share = total ? node.v / total : 0;
        }
    }
}

function stack(links, start, key, scale) {
    let offset = start;
    for (const link of links) {
        link[key] = offset;
        offset += link.v * scale;
    }
}

function assignPorts(nodes, scale) {
    for (const node of nodes) {
        node.outLinks.sort(
            (a, b) =>
                kindOrder(a.targetNode) - kindOrder(b.targetNode) ||
                a.targetNode.column - b.targetNode.column ||
                a.targetNode.y - b.targetNode.y
        );
        stack(node.outLinks, node.y, "sy", scale);
        node.inLinks.sort((a, b) => a.sourceNode.column - b.sourceNode.column || a.sourceNode.y - b.sourceNode.y);
        stack(node.inLinks, node.y, "ty", scale);
    }
}

function shapeRibbon(link, scale) {
    const w = Math.max(link.v * scale, MIN_LINK_WIDTH);
    const x0 = link.sourceNode.x + NODE_WIDTH;
    const x1 = link.targetNode.x;
    const xm = (x0 + x1) / 2;
    const {sy, ty} = link;
    link.path =
        `M${x0},${sy} C${xm},${sy} ${xm},${ty} ${x1},${ty} ` +
        `L${x1},${ty + w} C${xm},${ty + w} ${xm},${sy + w} ${x0},${sy + w} Z`;
    link.x0 = x0;
    link.x1 = x1;
    link.share = link.sourceNode.v ? link.v / link.sourceNode.v : 0;
}

function shapeArc(link, scale) {
    const sx = link.sourceNode.x + NODE_WIDTH / 2;
    const tx = link.targetNode.x + NODE_WIDTH / 2;
    const sy = link.sourceNode.y;
    const ty = link.targetNode.y;
    const distance = Math.abs(link.sourceNode.column - link.targetNode.column);
    const top = Math.max(Math.min(sy, ty) - 22 - 12 * Math.min(distance, 4), 6);
    link.path = `M${sx},${sy} C${sx},${top} ${tx},${top} ${tx},${ty}`;
    link.strokeWidth = Math.min(Math.max(link.v * scale, 1.5), 8);
    // Dashes and gaps grow with the stroke, so thick arcs still read as dashed
    const dash = Math.round(Math.max(6, link.strokeWidth * 1.6));
    link.dashArray = `${dash} ${dash}`;
    link.labelX = (sx + tx) / 2;
    link.labelY = 0.125 * (sy + ty) + 0.75 * top - 6;
    link.share = link.sourceNode.v ? link.v / link.sourceNode.v : 0;
}

export function computeLayout(data, measure, {width, height}) {
    const {nodes, forward, backward, total} = buildGraph(data, measure);
    const columns = groupColumns(nodes);
    const pad = {top: backward.length ? 72 : 20, bottom: 20, left: 4, right: 190};
    const scale = computeScale(columns, height - pad.top - pad.bottom);
    const step = columns.length > 1 ? (width - pad.left - pad.right - NODE_WIDTH) / (columns.length - 1) : 0;
    placeNodes(columns, {pad, step, scale, height, total});
    assignPorts(nodes, scale);
    forward.forEach((link) => shapeRibbon(link, scale));
    backward.forEach((link) => shapeArc(link, scale));
    return {nodes, forward, backward, total, width, height};
}

/** Minimum drawing width so that columns stay readable; wider data scrolls horizontally. */
export function minimumWidth(data) {
    const columnCount = Math.max(0, ...data.nodes.map((node) => node.column)) + 1;
    return columnCount * 150 + 190;
}
