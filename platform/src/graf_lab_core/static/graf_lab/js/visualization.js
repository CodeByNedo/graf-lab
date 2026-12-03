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

        const links = viewport.append("g")
            .attr("class", "graf-lab-edges")
            .selectAll("line")
            .data(edges)
            .join("line")
            .attr("stroke", config.edge.color)
            .attr("stroke-width", config.edge.width);

        const nodeGroups = viewport.append("g")
            .attr("class", "graf-lab-nodes")
            .selectAll("g")
            .data(nodes)
            .join("g")
            .attr("class", "graf-lab-node");

        if (config.node.shape === "circle") {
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

        if (config.node_label.visible) {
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
                .distance(120))
            .force("charge", d3.forceManyBody()
                .strength(-300))
            .force("center", d3.forceCenter(width / 2, height / 2))
            .force("collision", d3.forceCollide(config.node.size + 10));

        simulation.on("tick", () => {
            links
                .attr("x1", edge => edge.source.x)
                .attr("y1", edge => edge.source.y)
                .attr("x2", edge => edge.target.x)
                .attr("y2", edge => edge.target.y);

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