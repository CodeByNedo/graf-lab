(function () {
    "use strict";

    const interactionStrategies = new Map();
    const MIN_ZOOM = 0.005;
    const MAX_ZOOM = 8;
    const LAYOUT_ITERATIONS = 300;
    const FIT_PADDING = 64;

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
                .scaleExtent([MIN_ZOOM, MAX_ZOOM])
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
                    context.changes.call("view");
                });

            svg.call(zoomBehavior);
            context.zoomBehavior = zoomBehavior;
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
                    // Fixed coordinates keep the node where the user drops it.
                    node.fx = event.x;
                    node.fy = event.y;
                })
                .on("end", event => {
                    if (!event.active) {
                        simulation.alphaTarget(0);
                    }
                });

            nodeGroups
                .style("cursor", "grab")
                .call(dragBehavior);
        }

        // Mouseover highlighting
        if (interactions.mouseover) {
            nodeGroups
                .on("mouseenter.highlight", function () {
                    d3.select(this).classed("is-hovered", true);
                })
                .on("mouseleave.highlight", function () {
                    d3.select(this).classed("is-hovered", false);
                });
            nodeGroups.append("title").text(node => [
                `ID: ${node.id}`,
                ...Object.entries(node.attributes).map(([name, value]) => `${name}: ${value}`),
            ].join("\n"));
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
                .attr("fill", `var(--graf-lab-node-text, ${config.node_label.color})`)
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
                .attr("fill", `var(--graf-lab-node-fill, ${config.node.color})`)
                .attr("stroke", `var(--graf-lab-node-border, ${config.edge.color})`);
            if (config.node_label.visible && lines.length > 1) {
                const y = -node.blockHeight / 2 + padding + lineHeight;
                group.append("line")
                    .attr("x1", -node.blockWidth / 2)
                    .attr("x2", node.blockWidth / 2)
                    .attr("y1", y)
                    .attr("y2", y)
                    .attr("stroke", `var(--graf-lab-node-border, ${config.edge.color})`);
            }
        });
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
        const changes = d3.dispatch("draw", "view");
        GrafLabGeometry.prepareEdges(edges);
        let spacing = 100;

        // Re-rendering a container replaces the previous simulation and drawing.
        if (container.grafLabContext) container.grafLabContext.simulation.stop();
        d3.select(container).selectAll("svg").remove();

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
                .attr("fill", `var(--graf-lab-edge-color, ${config.edge.color})`);
        }

        const links = viewport.append("g")
            .attr("class", "graf-lab-edges")
            .selectAll("path")
            .data(edges)
            .join("path")
            .attr("fill", "none")
            .attr("marker-end", graph.directed ? `url(#${markerId})` : null)
            .attr("stroke", `var(--graf-lab-edge-color, ${config.edge.color})`)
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
                .attr("fill", `var(--graf-lab-node-fill, ${config.node.color})`);
        } else {
            nodeGroups.append("rect")
                .attr("x", -config.node.size)
                .attr("y", -config.node.size)
                .attr("width", config.node.size * 2)
                .attr("height", config.node.size * 2)
                .attr("fill", `var(--graf-lab-node-fill, ${config.node.color})`);
            nodes.forEach(node => {
                node.blockWidth = config.node.size * 2;
                node.blockHeight = config.node.size * 2;
            });
        }

        if (config.node_label.visible && !showBlocks) {
            nodeGroups.append("text")
                .attr("text-anchor", "middle")
                .attr("y", config.node.size + config.node_label.font_size)
                .attr("fill", `var(--graf-lab-node-text, ${config.node_label.color})`)
                .attr("font-size", config.node_label.font_size)
                .text(node => resolveLabel(node, config.node_label));
        }

        const edgeLabels = viewport.append("g")
            .attr("class", "graf-lab-edge-labels")
            .selectAll("text")
            .data(config.edge_label.visible ? edges : [])
            .join("text")
            .attr("text-anchor", "middle")
            .attr("fill", `var(--graf-lab-node-text, ${config.edge_label.color})`)
            .attr("font-size", config.edge_label.font_size)
            .text(edge => resolveLabel(edge, config.edge_label));

        const radius = node => GrafLabGeometry.nodeRadius(node, config.node.size);
        const linkForce = d3.forceLink(edges)
            .id(node => node.id)
            .distance(edge => radius(edge.source) + radius(edge.target) + spacing);
        const collisionForce = d3.forceCollide(node => radius(node) + spacing / 3)
            .iterations(3);
        const simulation = d3.forceSimulation(nodes)
            .force("link", linkForce)
            .force("charge", d3.forceManyBody()
                .strength(-450))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collision", collisionForce);

        function draw() {
            links.attr("d", edge => GrafLabGeometry.edgePath(edge, config.node.size));

            nodeGroups.attr(
                "transform",
                node => `translate(${node.x}, ${node.y})`
            );

            edgeLabels
                .attr("x", edge => (edge.source.x + edge.target.x) / 2)
                .attr("y", edge => (edge.source.y + edge.target.y) / 2 - 5);
            changes.call("draw");
        }
        simulation.on("tick", draw);

        function arrange() {
            // Start with enough room for all node sizes, including disconnected nodes.
            const columns = Math.ceil(Math.sqrt(nodes.length)) || 1;
            const largestRadius = d3.max(nodes, radius) ?? 0;
            const cell = largestRadius * 2 + spacing;
            nodes.forEach((node, index) => {
                node.fx = null;
                node.fy = null;
                node.x = (index % columns) * cell;
                node.y = Math.floor(index / columns) * cell;
                node.vx = 0;
                node.vy = 0;
            });
            simulation.stop().alpha(1).tick(LAYOUT_ITERATIONS);
            draw();
        }

        function fit() {
            if (!nodes.length) return;
            const bounds = viewport.node().getBBox();
            const viewWidth = container.clientWidth || width;
            const viewHeight = container.clientHeight || height;
            const scale = Math.max(MIN_ZOOM, Math.min(
                1.5,
                Math.max(1, viewWidth - FIT_PADDING) / Math.max(1, bounds.width),
                Math.max(1, viewHeight - FIT_PADDING) / Math.max(1, bounds.height)
            ));
            const transform = d3.zoomIdentity
                .translate(viewWidth / 2, viewHeight / 2)
                .scale(scale)
                .translate(-bounds.x - bounds.width / 2, -bounds.y - bounds.height / 2);
            if (context.zoomBehavior) {
                svg.call(context.zoomBehavior.transform, transform);
            } else {
                viewport.attr("transform", transform);
                changes.call("view");
            }
        }

        const context = {
            svg,
            viewport,
            nodeGroups,
            simulation,
            config,
            nodes,
            changes,
            fit,
            setSpacing(value) {
                if (!Number.isFinite(value) || value <= 0) {
                    throw new RangeError("Spacing must be a positive finite number");
                }
                spacing = value;
                linkForce.distance(edge => radius(edge.source) + radius(edge.target) + spacing);
                collisionForce.radius(node => radius(node) + spacing / 3);
                arrange();
                fit();
            },
            resize(newWidth, newHeight) {
                svg.attr("viewBox", [0, 0, newWidth, newHeight]);
                simulation.force("center", d3.forceCenter(newWidth / 2, newHeight / 2));
                fit();
            },
        };

        arrange();
        applyInteractions(context);
        if (!container.dataset.interactionStrategy) fit();
        container.grafLabContext = context;

        return context;
    }

    window.GrafLabVisualization = {
        renderDefaultGraph,
        applyDefaultInteractions,
        registerInteractionStrategy,
    };
})();
