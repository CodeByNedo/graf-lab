import json
from html.parser import HTMLParser

from graf_lab_api.models import Graph, Node, Edge
from graf_lab_api.plugins import (
    DataSourcePlugin,
    VisualizerPlugin,
    ConfigurableVisualizerPlugin,
)
from graf_lab_api.visualization import (
    VisualizationConfig,
    NodeStyle,
    LabelStyle,
)
from graf_lab_core.pipeline import render_graph


class StubDataSource(DataSourcePlugin):

    def load(self, parameters):
        graph = Graph()

        first = Node(id="n1")
        first.set_attribute("name", "Marko")
        first.set_attribute("age", 25)

        second = Node(id="n2")
        second.set_attribute("name", "Petar")
        second.set_attribute("age", 35)

        graph.add_node(first)
        graph.add_node(second)

        graph.add_edge(
            Edge(id="e1", source="n1", target="n2")
        )

        return graph


class StubConfigurableVisualizer(ConfigurableVisualizerPlugin):

    def configure(self):
        return VisualizationConfig(
            node=NodeStyle(color="#365427"),
            node_label=LabelStyle(attribute="name"),
        )


class StubCustomVisualizer(VisualizerPlugin):

    def render(self, graph):
        return f"<div>Nodes: {len(graph.nodes_view)}</div>"


class VisualizationParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.payload = None

    def handle_starttag(self, tag, attrs):
        attributes = dict(attrs)

        if (
            tag == "div"
            and "data-visualization" in attributes
        ):
            self.payload = json.loads(
                attributes["data-visualization"]
            )


def extract_payload(html):
    parser = VisualizationParser()
    parser.feed(html)

    assert parser.payload is not None

    return parser.payload


def test_pipeline_supports_configurable_visualizer():
    html = render_graph(
        StubDataSource(),
        StubConfigurableVisualizer(),
        {},
    )

    payload = extract_payload(html)

    assert len(payload["graph"]["nodes"]) == 2
    assert len(payload["graph"]["edges"]) == 1


def test_pipeline_preserves_visualization_configuration():
    html = render_graph(
        StubDataSource(),
        StubConfigurableVisualizer(),
        {},
    )

    payload = extract_payload(html)

    assert payload["config"]["node"]["color"] == "#365427"
    assert payload["config"]["node_label"]["attribute"] == "name"


def test_pipeline_supports_custom_visualizer():
    html = render_graph(
        StubDataSource(),
        StubCustomVisualizer(),
        {},
    )

    assert html == "<div>Nodes: 2</div>"


def test_pipeline_search_with_configurable_visualizer():
    html = render_graph(
        StubDataSource(),
        StubConfigurableVisualizer(),
        {},
        query="Marko",
    )

    payload = extract_payload(html)

    assert len(payload["graph"]["nodes"]) == 1
    assert payload["graph"]["nodes"][0]["id"] == "n1"
    assert payload["graph"]["edges"] == []


def test_pipeline_filter_with_configurable_visualizer():
    html = render_graph(
        StubDataSource(),
        StubConfigurableVisualizer(),
        {},
        filter_query="age > 30",
    )

    payload = extract_payload(html)

    assert len(payload["graph"]["nodes"]) == 1
    assert payload["graph"]["nodes"][0]["id"] == "n2"
    assert payload["graph"]["edges"] == []


def test_pipeline_combines_search_and_filter():
    html = render_graph(
        StubDataSource(),
        StubConfigurableVisualizer(),
        {},
        query="Marko",
        filter_query="age > 30",
    )

    payload = extract_payload(html)

    assert payload["graph"]["nodes"] == []
    assert payload["graph"]["edges"] == []


def test_pipeline_search_with_custom_visualizer():
    html = render_graph(
        StubDataSource(),
        StubCustomVisualizer(),
        {},
        query="Marko",
    )

    assert html == "<div>Nodes: 1</div>"


def test_pipeline_filter_with_custom_visualizer():
    html = render_graph(
        StubDataSource(),
        StubCustomVisualizer(),
        {},
        filter_query="age > 30",
    )

    assert html == "<div>Nodes: 1</div>"