(function () {
    "use strict";

    class BirdView {
        constructor(container, context) {
            if (!context.nodes.length) return;
            this.context = context;
            this.svg = d3.select(container).append("svg")
                .attr("role", "img")
                .attr("aria-label", "Mapa celog grafa i trenutno vidljivog područja");
            this.scene = this.svg.append("g");
            this.visibleArea = this.svg.append("rect").attr("class", "bird-view-area");

            context.changes.on("draw.bird-view", () => this.draw());
            context.changes.on("view.bird-view", () => this.updateVisibleArea());
            this.draw();
            container.hidden = false;
        }

        draw() {
            // Reuse the Main View drawing so both views have exactly the same layout.
            const drawing = this.context.viewport.node().cloneNode(true);
            drawing.removeAttribute("transform");
            drawing.querySelectorAll("text, title").forEach(element => element.remove());
            drawing.querySelectorAll("[tabindex]").forEach(element => element.removeAttribute("tabindex"));
            drawing.querySelectorAll(".is-hovered").forEach(element => element.classList.remove("is-hovered"));
            drawing.querySelectorAll(".graf-lab-node").forEach(element => {
                element.setAttribute("class", "bird-view-node");
            });
            this.scene.node().replaceChildren(drawing);

            const bounds = this.context.viewport.node().getBBox();
            const padding = Math.max(bounds.width, bounds.height, 1) * 0.05;
            this.svg.attr("viewBox", [
                bounds.x - padding,
                bounds.y - padding,
                Math.max(bounds.width, 1) + padding * 2,
                Math.max(bounds.height, 1) + padding * 2,
            ]);
            this.updateVisibleArea();
        }

        updateVisibleArea() {
            const { svg, viewport } = this.context;
            const viewBox = svg.node().viewBox.baseVal;
            const matrix = viewport.node().transform.baseVal.consolidate();
            const inverse = matrix ? matrix.matrix.inverse() : new DOMMatrix();
            const corners = [
                [viewBox.x, viewBox.y],
                [viewBox.x + viewBox.width, viewBox.y],
                [viewBox.x, viewBox.y + viewBox.height],
                [viewBox.x + viewBox.width, viewBox.y + viewBox.height],
            ].map(([x, y]) => new DOMPoint(x, y).matrixTransform(inverse));
            const left = d3.min(corners, point => point.x);
            const top = d3.min(corners, point => point.y);
            this.visibleArea
                .attr("x", left)
                .attr("y", top)
                .attr("width", d3.max(corners, point => point.x) - left)
                .attr("height", d3.max(corners, point => point.y) - top);
        }
    }

    window.GrafLabBirdView = BirdView;
})();
