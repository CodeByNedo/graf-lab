const assert = require("node:assert/strict");
const { readFileSync } = require("node:fs");
const { resolve } = require("node:path");
const { test } = require("node:test");
const vm = require("node:vm");

const sandbox = { window: {} };
const filename = resolve(__dirname, "../../platform/src/graf_lab_core/static/graf_lab/js/graph_geometry.js");
vm.runInNewContext(readFileSync(filename, "utf8"), sandbox);
const geometry = sandbox.window.GrafLabGeometry;

function connect(edges, nodes) {
    geometry.prepareEdges(edges);
    for (const edge of edges) {
        edge.source = nodes[edge.source];
        edge.target = nodes[edge.target];
    }
    return edges.map(edge => geometry.edgePath(edge, 20));
}

const nodes = {
    a: { id: "a", x: 0, y: 0 },
    b: { id: "b", x: 200, y: 0 },
};

test("a single edge ends on both circle boundaries", () => {
    const [path] = connect([{ source: "a", target: "b" }], nodes);
    assert.equal(path, "M20,0 Q100,0 180,0");
});

test("rectangle edges end on the rectangle border", () => {
    const blocks = {
        a: { ...nodes.a, blockWidth: 100, blockHeight: 60 },
        b: { ...nodes.b, blockWidth: 100, blockHeight: 60 },
    };
    const [path] = connect([{ source: "a", target: "b" }], blocks);
    assert.equal(path, "M50,0 Q100,0 150,0");
});

test("opposite directions bend on different sides", () => {
    const paths = connect([
        { source: "a", target: "b" },
        { source: "b", target: "a" },
    ], nodes);
    assert.match(paths[0], /Q100,-25 /);
    assert.match(paths[1], /Q100,25 /);
});

test("parallel edges in the same direction have distinct paths", () => {
    const paths = connect(Array.from({ length: 3 }, () => ({ source: "a", target: "b" })), nodes);
    assert.equal(new Set(paths).size, 3);
});

test("multiple self loops have distinct sizes", () => {
    const paths = connect(Array.from({ length: 3 }, () => ({ source: "a", target: "a" })), nodes);
    assert.equal(new Set(paths).size, 3);
    assert.ok(paths.every(path => path.includes(" C")));
});

test("node IDs cannot collide when grouping unrelated edges", () => {
    const edges = [
        { source: "a|b", target: "c" },
        { source: "a", target: "b|c" },
    ];
    geometry.prepareEdges(edges);
    assert.equal(edges[0].curveOffset, 0);
    assert.equal(edges[1].curveOffset, 0);
});

test("temporarily coincident nodes produce finite coordinates", () => {
    const paths = connect([{ source: "a", target: "b" }], {
        a: nodes.a, b: { ...nodes.b, x: 0 },
    });
    assert.ok(!/NaN|Infinity/.test(paths[0]));
});
