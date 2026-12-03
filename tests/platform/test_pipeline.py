from collections.abc import Mapping

import pytest

from graf_lab_api.models import Edge, Graph, Node
from graf_lab_api.plugins import DataSourcePlugin, VisualizerPlugin
from graf_lab_core.pipeline import render_graph


class StubDataSource(DataSourcePlugin):
    def __init__(self, graph: Graph):
        self.graph = graph
        self.received_parameters: Mapping[str, str] | None = None

    def load(self, parameters: Mapping[str, str]) -> Graph:
        self.received_parameters = parameters
        return self.graph


class StubVisualizer(VisualizerPlugin):
    def __init__(self):
        self.received_graph: Graph | None = None

    def render(self, graph: Graph) -> str:
        self.received_graph = graph
        return "<p>Stub visualization</p>"


@pytest.fixture
def graph():
    graph = Graph(directed=False)
    graph.add_node(Node(id="A", attributes={"name": "Ana", "age": 25}))
    graph.add_node(Node(id="B", attributes={"name": "Marko", "age": 35}))
    graph.add_node(Node(id="C", attributes={"name": "Jovana", "age": 17}))
    graph.add_edge(Edge(id="AB", source="A", target="B"))
    graph.add_edge(Edge(id="AC", source="A", target="C"))
    return graph


def test_passes_parameters_and_loaded_graph_to_plugins(graph):
    source = StubDataSource(graph)
    visualizer = StubVisualizer()
    parameters = {"path": "example.json"}

    html = render_graph(source, visualizer, parameters)

    assert source.received_parameters is parameters
    assert visualizer.received_graph is graph
    assert html == "<p>Stub visualization</p>"


@pytest.mark.parametrize(
    "query, expected_nodes, expected_edges",
    [
        (None, {"A", "B"}, {"AB"}),
        ("ana", {"A"}, set()),
    ],
)
def test_visualizer_receives_filtered_subgraph(
    graph, query, expected_nodes, expected_edges
):
    source = StubDataSource(graph)
    visualizer = StubVisualizer()

    html = render_graph(
        source, visualizer, {}, query=query, filter_query="age >= 18"
    )

    result = visualizer.received_graph
    assert result is not None
    assert set(result.nodes_view) == expected_nodes
    assert set(result.edges_view) == expected_edges
    assert result.directed is False
    assert set(graph.nodes_view) == {"A", "B", "C"}
    assert set(graph.edges_view) == {"AB", "AC"}
    assert html == "<p>Stub visualization</p>"


def test_invalid_filter_does_not_call_visualizer(graph):
    source = StubDataSource(graph)
    visualizer = StubVisualizer()

    with pytest.raises(ValueError, match="Invalid numeric value"):
        render_graph(source, visualizer, {}, filter_query="age >= unknown")

    assert visualizer.received_graph is None


@pytest.mark.parametrize(
    "query, expected_nodes, expected_edges",
    [
        ("ana", {"A", "C"}, {"AC"}),
        ("missing", set(), set()),
        ("", {"A", "B", "C"}, {"AB", "AC"}),
    ],
)
def test_visualizer_receives_search_subgraph(
    graph, query, expected_nodes, expected_edges
):
    source = StubDataSource(graph)
    visualizer = StubVisualizer()

    html = render_graph(source, visualizer, {}, query=query)

    result = visualizer.received_graph
    assert result is not None
    assert result is not graph
    assert set(result.nodes_view) == expected_nodes
    assert set(result.edges_view) == expected_edges
    assert result.directed is False
    assert set(graph.nodes_view) == {"A", "B", "C"}
    assert set(graph.edges_view) == {"AB", "AC"}
    assert html == "<p>Stub visualization</p>"
