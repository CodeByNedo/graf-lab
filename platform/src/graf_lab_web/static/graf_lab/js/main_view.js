(function () {
    "use strict";

    class MainView {
        constructor(container, context) {
            this.container = container;
            this.context = context;
            this.details = document.getElementById("node-details");
            this.zoomLevel = document.getElementById("zoom-level");
            this.bindControls();
            this.bindDetails();
            this.resizeObserver = new ResizeObserver(() => {
                const width = container.clientWidth;
                const height = container.clientHeight;
                if (width && height) context.resize(width, height);
            });
            this.resizeObserver.observe(container);
        }

        bindControls() {
            const { context } = this;
            const canZoom = Boolean(context.zoomBehavior && context.config.interactions.zoom);
            document.querySelectorAll("[data-zoom]").forEach(button => {
                button.disabled = !canZoom;
                button.addEventListener("click", () => {
                    context.svg.call(context.zoomBehavior.scaleBy, Number(button.dataset.zoom));
                });
            });
            document.getElementById("fit-graph").addEventListener("click", () => context.fit());
            if (context.zoomBehavior) {
                context.zoomBehavior.on("zoom.main-view", event => {
                    this.updateZoomLevel(event.transform);
                });
                this.updateZoomLevel(d3.zoomTransform(context.svg.node()));
            }

            const spacing = document.getElementById("graph-spacing");
            const spacingValue = document.getElementById("spacing-value");
            spacing.addEventListener("input", () => {
                spacingValue.textContent = spacing.value;
            });
            spacing.addEventListener("change", () => context.setSpacing(Number(spacing.value)));
        }

        updateZoomLevel(transform) {
            this.zoomLevel.textContent = `${Math.round(transform.k * 100)}%`;
        }

        bindDetails() {
            const { context } = this;
            if (!context.config.interactions.mouseover || this.container.dataset.interactionStrategy) return;

            context.nodeGroups
                .attr("tabindex", 0)
                .attr("aria-label", node => `Čvor ${node.id}`)
                .on("mouseenter.details focusin.details", (event, node) => this.showDetails(node))
                .on("mouseleave.details focusout.details", () => { this.details.hidden = true; });
            // The panel replaces the browser's native tooltip in Main View.
            context.nodeGroups.selectAll("title").remove();
        }

        showDetails(node) {
            const content = this.details.querySelector("dl");
            content.replaceChildren();
            const attributes = [["ID", node.id], ...Object.entries(node.attributes)];
            for (const [name, value] of attributes) {
                const term = document.createElement("dt");
                const description = document.createElement("dd");
                term.textContent = name;
                description.textContent = String(value);
                content.append(term, description);
            }
            this.details.hidden = false;
        }
    }

    window.GrafLabMainView = MainView;
})();
