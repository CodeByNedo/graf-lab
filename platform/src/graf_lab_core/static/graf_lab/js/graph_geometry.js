(function () {
    "use strict";

    function prepareEdges(edges) {
        const groups = new Map();
        for (const edge of edges) {
            const pair = [edge.source, edge.target].sort();
            const key = JSON.stringify(pair);
            if (!groups.has(key)) groups.set(key, []);
            groups.get(key).push(edge);
        }

        for (const group of groups.values()) {
            group.forEach((edge, index) => {
                edge.loopIndex = index;
                const direction = edge.source < edge.target ? 1 : -1;
                edge.curveOffset = (index - (group.length - 1) / 2) * 50 * direction;
            });
        }
    }

    function nodeRadius(node, size) {
        return node.blockWidth === undefined
            ? size
            : Math.hypot(node.blockWidth, node.blockHeight) / 2;
    }

    function nodeBoundary(node, dx, dy, size) {
        const scale = node.blockWidth === undefined
            ? size / (Math.hypot(dx, dy) || 1)
            : Math.min(
                node.blockWidth / (2 * Math.abs(dx) || Number.EPSILON),
                node.blockHeight / (2 * Math.abs(dy) || Number.EPSILON)
            );
        return [node.x + dx * scale, node.y + dy * scale];
    }

    function edgePath(edge, size) {
        const source = edge.source;
        const target = edge.target;
        if (source === target) {
            const radius = Math.max(
                source.blockWidth || size * 2,
                source.blockHeight || size * 2
            ) * 0.6 + edge.loopIndex * 30;
            const start = nodeBoundary(source, 1, -1, size);
            const end = nodeBoundary(source, -1, -1, size);
            return `M${start} C${source.x + radius},${source.y - radius * 2} ` +
                `${source.x - radius},${source.y - radius * 2} ${end}`;
        }

        const dx = target.x - source.x || Number.EPSILON;
        const dy = target.y - source.y;
        const distance = Math.hypot(dx, dy);
        const cx = (source.x + target.x) / 2 - dy / distance * edge.curveOffset;
        const cy = (source.y + target.y) / 2 + dx / distance * edge.curveOffset;
        const start = nodeBoundary(source, cx - source.x, cy - source.y, size);
        const end = nodeBoundary(target, cx - target.x, cy - target.y, size);
        return `M${start} Q${cx},${cy} ${end}`;
    }

    window.GrafLabGeometry = { prepareEdges, nodeRadius, edgePath };
})();
