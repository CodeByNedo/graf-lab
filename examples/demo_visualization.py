"""Demonstrate configurable and custom graph visualizers."""

from html import escape
from pathlib import Path

from graf_lab_api.models import Graph, Node, Edge
from graf_lab_api.plugins import (
    ConfigurableVisualizerPlugin,
    VisualizerPlugin,
)
from graf_lab_api.visualization import (
    VisualizationConfig,
    NodeStyle,
    EdgeStyle,
    LabelStyle,
    InteractionConfig,
)


class ConfigurableExampleVisualizer(ConfigurableVisualizerPlugin):
    """Use platform rendering with custom configuration."""

    def configure(self) -> VisualizationConfig:
        return VisualizationConfig(
            node=NodeStyle(
                shape="circle",
                color="#3498db",
                size=25,
            ),
            edge=EdgeStyle(
                color="#555555",
                width=2,
            ),
            node_label=LabelStyle(
                attribute="name",
                font_size=14,
            ),
            interactions=InteractionConfig(
                pan=True,
                zoom=True,
                drag=True,
                mouseover=True,
            ),
        )
    
class CustomInteractionExampleVisualizer(ConfigurableVisualizerPlugin):
    """Use default rendering with custom interactions."""

    def configure(self) -> VisualizationConfig:
        return VisualizationConfig(
            interaction_strategy="custom-click",
        )


class CustomExampleVisualizer(VisualizerPlugin):
    """Provide independent rendering and behavior."""

    def render(self, graph: Graph) -> str:
        nodes = "".join(
            f'<button type="button" class="custom-node">'
            f'{escape(node.id)}</button>'
            for node in graph.nodes_view.values()
        )

        edges = "".join(
            f"<li>{escape(edge.source)} — "
            f"{escape(edge.target)}</li>"
            for edge in graph.edges_view.values()
        )

        return (
            '<div class="custom-visualization">'
            f"<div>{nodes}</div>"
            f"<ul>{edges}</ul>"
            "</div>"
        )


def create_graph() -> Graph:
    """Create a sample graph for demonstration."""
    graph = Graph(directed=False)

    for name in ("Marko", "Petar", "Nikola", "Stefan"):
        node = Node(id=name)
        node.set_attribute("name", name)
        graph.add_node(node)

    graph.add_edge(
        Edge(id="e1", source="Marko", target="Petar")
    )
    graph.add_edge(
        Edge(id="e2", source="Marko", target="Nikola")
    )
    graph.add_edge(
        Edge(id="e3", source="Petar", target="Stefan")
    )
    graph.add_edge(
        Edge(id="e4", source="Nikola", target="Stefan")
    )

    return graph


def main() -> None:
    """Generate an HTML page demonstrating both approaches."""
    graph = create_graph()

    configurable_html = ConfigurableExampleVisualizer().render(graph)
    custom_interaction_html = CustomInteractionExampleVisualizer().render(graph)
    custom_html = CustomExampleVisualizer().render(graph)

    html = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>Graf Lab - Visualization Demo</title>

    <link rel="stylesheet"
          href="../platform/src/graf_lab_core/static/graf_lab/css/visualization.css">

    <script src="https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"></script>
</head>
<body>
    <h1>Graf Lab - Visualization Demo</h1>

    <h2>Configurable visualization</h2>
    {configurable_html}

    <h2>Custom interaction strategy</h2>
    {custom_interaction_html}

    <h2>Custom visualization</h2>
    {custom_html}

  <script src="../platform/src/graf_lab_core/static/graf_lab/js/graph_geometry.js"></script>
  <script src="../platform/src/graf_lab_core/static/graf_lab/js/visualization.js"></script>

    <script>
        GrafLabVisualization.registerInteractionStrategy(
            "custom-click",
            function (context) {{
                context.nodeGroups
                    .style("cursor", "pointer")
                    .on("click", function () {{
                        d3.select(this)
                            .select("circle, rect")
                            .attr("fill", "#e74c3c");
                    }});
            }}
        );

        document.querySelectorAll(".graf-lab-visualization")
            .forEach(container => {{
                GrafLabVisualization.renderDefaultGraph(container);
            }});

        document.querySelectorAll(".custom-node")
            .forEach(node => {{
                node.addEventListener("click", () => {{
                    node.style.backgroundColor = "#e74c3c";
                    node.style.color = "white";
                }});
            }});
    </script>
</body>
</html>
"""

    output = Path(__file__).with_suffix(".html")
    output.write_text(html, encoding="utf-8")

    print(f"Demo generated: {output}")


if __name__ == "__main__":
    main()
