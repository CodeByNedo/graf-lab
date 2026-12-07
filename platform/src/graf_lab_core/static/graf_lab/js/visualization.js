(function () {
    "use strict";

    const interactionStrategies = new Map();

    function registerInteractionStrategy(name, strategy) {
        if (typeof name !== "string" || !name.trim()) {
            throw new TypeError("Strategy name must be a non-empty string");
        }

        if (typeof strategy !== "function") {
            throw new TypeError("Interaction strategy must be a function");
        }

        if (interactionStrategies.has(name)) {
            throw new Error(`Interaction strategy already registered: ${name}`);
        }

        interactionStrategies.set(name, strategy);
    }

    function resolveInteractionStrategy(container) {
        const name = container.dataset.interactionStrategy;

        if (name === undefined) {
            return applyDefaultInteractions;
        }

        if (!interactionStrategies.has(name)) {
            throw new Error(`Unknown interaction strategy: ${name}`);
        }

        return interactionStrategies.get(name);
    }

    function resolveLabel(element, style) {
        if (style.attribute === null) {
            return element.id;
        }

        return Object.hasOwn(element.attributes, style.attribute)
            ? String(element.attributes[style.attribute])
            : element.id;
    }

    function applyDefaultInteractions(context) {
        const {
            svg,
            viewport,
            nodeGroups,
            simulation,
            config,
        } = context;

        const interactions = config.interactions;

        // Pan and zoom
        if (interactions.pan || interactions.zoom) {
            const zoomBehavior = d3.zoom()
                .scaleExtent([0.2, 5])
                .filter(event => {
                    if (
                        event.type === "wheel" ||
                        event.type === "dblclick"
                    ) {
                        return interactions.zoom;
                    }

                    if (event.type === "mousedown") {
                        return interactions.pan && event.button === 0;
                    }

                    return false;
                })
                .on("zoom", event => {
                    viewport.attr("transform", event.transform);
                });

            svg.call(zoomBehavior);
        }

        // Node dragging
        if (interactions.drag) {
            const dragBehavior = d3.drag()
                .on("start", (event, node) => {
                    if (!event.active) {
                        simulation.alphaTarget(0.3).restart();
                    }

                    node.fx = node.x;
                    node.fy = node.y;
                })
                .on("drag", (event, node) => {
                    node.fx = event.x;
                    node.fy = event.y;
                })
                .on("end", (event, node) => {
                    if (!event.active) {
                        simulation.alphaTarget(0);
                    }

                    node.fx = null;
                    node.fy = null;
                });

            nodeGroups
                .style("cursor", "grab")
                .call(dragBehavior);
        }

        // Mouseover highlighting
        if (interactions.mouseover) {
            nodeGroups
                .on("mouseenter", function () {
                    d3.select(this)
                        .select("circle, rect")
                        .attr("stroke", "#333333")
                        .attr("stroke-width", 3);
                })
                .on("mouseleave", function () {
                    d3.select(this)
                        .select("circle, rect")
                        .attr("stroke", null)
                        .attr("stroke-width", null);
                });
        }
    }

    function drawBlocks(nodeGroups, config) {
        nodeGroups.each(function (node) {
            const group = d3.select(this);
            const padding = 12;
            const lineHeight = config.node_label.font_size + 6;
            const lines = [];
            if (config.node_label.visible) {
                lines.push(resolveLabel(node, config.node_label));
            }
            for (const [name, value] of Object.entries(node.attributes)) {
                lines.push(`${name}: ${value}`);
            }

            const text = group.append("text")
                .attr("fill", config.node_label.color)
                .attr("font-size", config.node_label.font_size);
            text.selectAll("tspan")
                .data(lines)
                .join("tspan")
                .attr("x", padding)
                .attr("y", (_, index) => padding + lineHeight * (index + 0.8))
                .attr("font-weight", (_, index) => (
                    config.node_label.visible && index === 0 ? "bold" : "normal"
                ))
                .text(line => line);

            const bounds = text.node().getBBox();
            node.blockWidth = Math.max(config.node.size * 2, bounds.width + padding * 2);
            node.blockHeight = Math.max(config.node.size * 2, lines.length * lineHeight + padding * 2);
            text.attr("transform", `translate(${-node.blockWidth / 2}, ${-node.blockHeight / 2})`);
            group.insert("rect", "text")
                .attr("x", -node.blockWidth / 2)
                .attr("y", -node.blockHeight / 2)
                .attr("width", node.blockWidth)
                .attr("height", node.blockHeight)
                .attr("rx", 6)
                .attr("fill", config.node.color)
                .attr("stroke", config.edge.color);
        });
    }

    function nodeBoundary(node, dx, dy, size) {
        const distance = Math.hypot(dx, dy) || 1;
        const scale = node.blockWidth === undefined
            ? size / distance
            : Math.min(
                node.blockWidth / (2 * Math.abs(dx) || Number.EPSILON),
                node.blockHeight / (2 * Math.abs(dy) || Number.EPSILON)
            );
        return [node.x + dx * scale, node.y + dy * scale];
    }

    function edgePath(edge, size, reciprocal) {
        const source = edge.source;
        const target = edge.target;
        if (source === target) {
            const radius = Math.max(source.blockWidth || size * 2, source.blockHeight || size * 2) * 0.6;
            const start = nodeBoundary(source, 1, -1, size);
            const end = nodeBoundary(source, -1, -1, size);
            return `M${start} C${source.x + radius},${source.y - radius * 2} ${source.x - radius},${source.y - radius * 2} ${end}`;
        }
        const dx = target.x - source.x;
        const dy = target.y - source.y;
        const distance = Math.hypot(dx, dy) || 1;
        const bend = reciprocal ? 35 : 0;
        const cx = (source.x + target.x) / 2 - dy / distance * bend;
        const cy = (source.y + target.y) / 2 + dx / distance * bend;
        const start = nodeBoundary(source, cx - source.x, cy - source.y, size);
        const end = nodeBoundary(target, cx - target.x, cy - target.y, size);
        return `M${start} Q${cx},${cy} ${end}`;
    }

    function renderDefaultGraph(
        container,
        applyInteractions = resolveInteractionStrategy(container)
    ) {
        if (typeof applyInteractions !== "function") {
            throw new TypeError("Interaction strategy must be a function");
        }
        const payload = JSON.parse(container.dataset.visualization);
        const { graph, config } = payload;

        const width = container.clientWidth || 800;
        const height = container.clientHeight || 500;

        const nodes = graph.nodes.map(node => ({ ...node }));
        const edges = graph.edges.map(edge => ({ ...edge }));

        const svg = d3.select(container)
            .append("svg")
            .attr("width", "100%")
            .attr("height", "100%")
            .attr("viewBox", [0, 0, width, height]);

        const viewport = svg.append("g");

        // A unique marker keeps multiple visualizations independent on one page.
        const markerId = `graf-lab-arrow-${crypto.randomUUID()}`;
        if (graph.directed) {
            svg.append("defs").append("marker")
                .attr("id", markerId)
                .attr("viewBox", "0 -5 10 10")
                .attr("refX", 10)
                .attr("refY", 0)
                .attr("markerWidth", 7)
                .attr("markerHeight", 7)
                .attr("orient", "auto")
                .append("path")
                .attr("d", "M0,-5L10,0L0,5")
                .attr("fill", config.edge.color);
        }
        const connections = new Set(edges.map(edge => JSON.stringify([edge.source, edge.target])));

        const links = viewport.append("g")
            .attr("class", "graf-lab-edges")
            .selectAll("path")
            .data(edges)
            .join("path")
            .attr("fill", "none")
            .attr("marker-end", graph.directed ? `url(#${markerId})` : null)
            .attr("stroke", config.edge.color)
            .attr("stroke-width", config.edge.width);

        const nodeGroups = viewport.append("g")
            .attr("class", "graf-lab-nodes")
            .selectAll("g")
            .data(nodes)
            .join("g")
            .attr("class", "graf-lab-node");

        const showBlocks = config.node.shape === "rectangle" && config.node.show_attributes;
        if (showBlocks) {
            drawBlocks(nodeGroups, config);
        } else if (config.node.shape === "circle") {
            nodeGroups.append("circle")
                .attr("r", config.node.size)
                .attr("fill", config.node.color);
        } else {
            nodeGroups.append("rect")
                .attr("x", -config.node.size)
                .attr("y", -config.node.size)
                .attr("width", config.node.size * 2)
                .attr("height", config.node.size * 2)
                .attr("fill", config.node.color);
        }

        if (config.node_label.visible && !showBlocks) {
            nodeGroups.append("text")
                .attr("text-anchor", "middle")
                .attr("y", config.node.size + config.node_label.font_size)
                .attr("fill", config.node_label.color)
                .attr("font-size", config.node_label.font_size)
                .text(node => resolveLabel(node, config.node_label));
        }

        const edgeLabels = viewport.append("g")
            .attr("class", "graf-lab-edge-labels")
            .selectAll("text")
            .data(config.edge_label.visible ? edges : [])
            .join("text")
            .attr("text-anchor", "middle")
            .attr("fill", config.edge_label.color)
            .attr("font-size", config.edge_label.font_size)
            .text(edge => resolveLabel(edge, config.edge_label));

        const simulation = d3.forceSimulation(nodes)
            .force("link", d3.forceLink(edges)
                .id(node => node.id)
                .distance(showBlocks ? 260 : 120))
            .force("charge", d3.forceManyBody()
                .strength(-300))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collision", d3.forceCollide(node => (
                showBlocks
                    ? Math.hypot(node.blockWidth, node.blockHeight) / 2 + 16
                    : config.node.size + 10
            )));

        simulation.on("tick", () => {
            links.attr("d", edge => edgePath(
                edge,
                config.node.size,
                graph.directed && connections.has(JSON.stringify([edge.target.id, edge.source.id]))
            ));

            nodeGroups.attr(
                "transform",
                node => `translate(${node.x}, ${node.y})`
            );

            edgeLabels
                .attr("x", edge => (edge.source.x + edge.target.x) / 2)
                .attr("y", edge => (edge.source.y + edge.target.y) / 2 - 5);
        });

        const context = {
            svg,
            viewport,
            nodeGroups,
            simulation,
            config,
        };

        applyInteractions(context);

        return context;
    }

    window.GrafLabVisualization = {
        renderDefaultGraph,
        applyDefaultInteractions,
        registerInteractionStrategy,
    };
})();
