"""Generate a browser demo of block nodes and directed edges."""

from datetime import date
from pathlib import Path

from graf_lab_api.models import Edge, Graph, Node
from graf_lab_block import BlockVisualizerPlugin


def main():
    graph = Graph()
    graph.add_node(Node(id="ana", attributes={
        "name": "Ana", "age": 25, "city": "Novi Sad",
        "joined": date(2026, 12, 3),
    }))
    graph.add_node(Node(id="marko", attributes={
        "name": "Marko", "age": 30, "role": "Software developer",
    }))
    graph.add_node(Node(id="isolated"))
    graph.add_edge(Edge(source="ana", target="marko"))
    graph.add_edge(Edge(source="marko", target="ana"))
    graph.add_edge(Edge(source="marko", target="marko"))
    graph.add_edge(Edge(source="marko", target="marko"))


    plugin = BlockVisualizerPlugin()
    html = f"""<!doctype html>
<html lang="sr">
<head>
    <meta charset="utf-8">
    <title>Graf Lab — Block Visualizer</title>
    <link rel="stylesheet" href="../platform/src/graf_lab_core/static/graf_lab/css/visualization.css">
    <script src="https://cdn.jsdelivr.net/npm/d3@7/dist/d3.min.js"></script>
</head>
<body>
    <h1>Block Visualizer</h1>
    {plugin.render(graph)}
    <h2>Prazan graf</h2>
    {plugin.render(Graph())}
    <script src="../platform/src/graf_lab_core/static/graf_lab/js/graph_geometry.js"></script>
    <script src="../platform/src/graf_lab_core/static/graf_lab/js/visualization.js"></script>
    <script>
        document.querySelectorAll('.graf-lab-visualization').forEach(container => {{
            GrafLabVisualization.renderDefaultGraph(container);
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
