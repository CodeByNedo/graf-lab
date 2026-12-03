import json
from dataclasses import asdict
from datetime import date
from html.parser import HTMLParser

import pytest

from graf_lab_api.models import Graph, Node, Edge
from graf_lab_api.plugins import (
    VisualizerPlugin,
    ConfigurableVisualizerPlugin,
)
from graf_lab_api.rendering import render_default_graph
from graf_lab_api.visualization import (
    VisualizationConfig,
    NodeStyle,
    EdgeStyle,
    LabelStyle,
    InteractionConfig
)


# Test helpers


class VisualizationHTMLParser(HTMLParser):

    def __init__(self):
        super().__init__()
        self.elements = []

    def handle_starttag(self, tag, attrs):
        self.elements.append((tag, dict(attrs)))


def extract_payload(html):
    parser = VisualizationHTMLParser()
    parser.feed(html)

    for tag, attributes in parser.elements:
        if (
            tag == "div"
            and attributes.get("class") == "graf-lab-visualization"
        ):
            return json.loads(attributes["data-visualization"])

    raise AssertionError("Visualization element not found")


@pytest.fixture
def graph():
    graph = Graph(directed=True)

    first = Node(id="n1")
    first.set_attribute("name", "Marko")
    first.set_attribute("age", 25)

    second = Node(id="n2")
    second.set_attribute("name", "Petar")

    graph.add_node(first)
    graph.add_node(second)

    edge = Edge(id="e1", source="n1", target="n2")
    edge.set_attribute("relationship", "knows")

    graph.add_edge(edge)

    return graph


# Renderer tests


def test_renderer_returns_string(graph):
    result = render_default_graph(
        graph, VisualizationConfig()
    )

    assert isinstance(result, str)


def test_renderer_returns_visualization_container(graph):
    html = render_default_graph(
        graph, VisualizationConfig()
    )

    parser = VisualizationHTMLParser()
    parser.feed(html)

    assert len(parser.elements) == 1

    tag, attributes = parser.elements[0]

    assert tag == "div"
    assert attributes["class"] == "graf-lab-visualization"
    assert "data-visualization" in attributes
    assert html.endswith("</div>")


def test_renderer_contains_graph_and_configuration(graph):
    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert "graph" in payload
    assert "config" in payload


def test_renderer_serializes_empty_graph():
    payload = extract_payload(
        render_default_graph(
            Graph(), VisualizationConfig()
        )
    )

    assert payload["graph"]["nodes"] == []
    assert payload["graph"]["edges"] == []


def test_renderer_serializes_nodes(graph):
    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert payload["graph"]["nodes"] == [
        {
            "id": "n1",
            "attributes": {
                "name": "Marko",
                "age": 25,
            },
        },
        {
            "id": "n2",
            "attributes": {
                "name": "Petar",
            },
        },
    ]


def test_renderer_serializes_edges(graph):
    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert payload["graph"]["edges"] == [
        {
            "id": "e1",
            "source": "n1",
            "target": "n2",
            "attributes": {
                "relationship": "knows",
            },
        }
    ]


@pytest.mark.parametrize("directed", [True, False])
def test_renderer_preserves_graph_direction(directed):
    graph = Graph(directed=directed)

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert payload["graph"]["directed"] is directed


def test_renderer_serializes_all_node_attribute_types():
    graph = Graph()

    node = Node(id="n1")
    node.set_attribute("integer", 25)
    node.set_attribute("decimal", 3.14)
    node.set_attribute("text", "Example")
    node.set_attribute("date", date(2026, 11, 30))

    graph.add_node(node)

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    attributes = payload["graph"]["nodes"][0]["attributes"]

    assert attributes["integer"] == 25
    assert type(attributes["integer"]) is int

    assert attributes["decimal"] == 3.14
    assert type(attributes["decimal"]) is float

    assert attributes["text"] == "Example"
    assert attributes["date"] == "2026-11-30"


def test_renderer_serializes_all_edge_attribute_types(graph):
    edge = graph.get_edge("e1")

    edge.set_attribute("integer", 10)
    edge.set_attribute("decimal", 2.5)
    edge.set_attribute("text", "Connection")
    edge.set_attribute("date", date(2026, 11, 30))

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    attributes = payload["graph"]["edges"][0]["attributes"]

    assert attributes["integer"] == 10
    assert type(attributes["integer"]) is int

    assert attributes["decimal"] == 2.5
    assert type(attributes["decimal"]) is float

    assert attributes["text"] == "Connection"
    assert attributes["date"] == "2026-11-30"


def test_renderer_supports_cyclic_graph(graph):
    graph.add_edge(
        Edge(id="e2", source="n2", target="n1")
    )

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    edges = payload["graph"]["edges"]

    assert len(edges) == 2
    assert edges[0]["source"] == "n1"
    assert edges[0]["target"] == "n2"
    assert edges[1]["source"] == "n2"
    assert edges[1]["target"] == "n1"


def test_renderer_supports_self_loop(graph):
    graph.add_edge(
        Edge(id="e2", source="n1", target="n1")
    )

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    edge = payload["graph"]["edges"][1]

    assert edge["source"] == "n1"
    assert edge["target"] == "n1"


def test_renderer_supports_parallel_edges(graph):
    graph.add_edge(
        Edge(id="e2", source="n1", target="n2")
    )

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    edges = payload["graph"]["edges"]

    assert len(edges) == 2
    assert edges[0]["id"] == "e1"
    assert edges[1]["id"] == "e2"


def test_renderer_supports_disconnected_nodes(graph):
    graph.add_node(Node(id="n3"))

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    nodes = payload["graph"]["nodes"]

    assert len(nodes) == 3
    assert nodes[2]["id"] == "n3"


def test_renderer_supports_nodes_without_attributes():
    graph = Graph()
    graph.add_node(Node(id="n1"))

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert payload["graph"]["nodes"][0]["attributes"] == {}


def test_renderer_supports_edges_without_attributes(graph):
    graph.add_edge(
        Edge(id="e2", source="n2", target="n1")
    )

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert payload["graph"]["edges"][1]["attributes"] == {}


def test_renderer_serializes_default_configuration(graph):
    config = VisualizationConfig()

    payload = extract_payload(
        render_default_graph(graph, config)
    )

    assert payload["config"] == asdict(config)


def test_renderer_serializes_custom_configuration(graph):
    config = VisualizationConfig(
        node=NodeStyle(
            shape="rectangle",
            color="#ff0000",
            size=30,
        ),
        edge=EdgeStyle(
            color="#000000",
            width=3,
        ),
        node_label=LabelStyle(
            attribute="name",
            color="#ffffff",
            font_size=16,
        ),
        edge_label=LabelStyle(
            visible=True,
            attribute="relationship",
        ),
    )

    payload = extract_payload(
        render_default_graph(graph, config)
    )

    assert payload["config"] == asdict(config)


def test_renderer_preserves_unicode(graph):
    graph.get_node("n1").set_attribute(
        "name", "Đorđe Petrović"
    )

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    assert (
        payload["graph"]["nodes"][0]["attributes"]["name"]
        == "Đorđe Petrović"
    )


def test_renderer_escapes_html_characters(graph):
    value = '<span title="example">Text & more</span>'

    graph.get_node("n1").set_attribute("name", value)

    html = render_default_graph(
        graph, VisualizationConfig()
    )

    parser = VisualizationHTMLParser()
    parser.feed(html)

    assert len(parser.elements) == 1
    assert parser.elements[0][0] == "div"
    assert "<span" not in html

    payload = extract_payload(html)

    assert (
        payload["graph"]["nodes"][0]["attributes"]["name"]
        == value
    )


def test_renderer_escapes_configuration_values(graph):
    color = 'example" <span> &'

    config = VisualizationConfig(
        node=NodeStyle(color=color)
    )

    html = render_default_graph(graph, config)

    parser = VisualizationHTMLParser()
    parser.feed(html)

    assert len(parser.elements) == 1

    payload = extract_payload(html)

    assert payload["config"]["node"]["color"] == color


def test_renderer_does_not_modify_graph(graph):
    node = graph.get_node("n1")
    edge = graph.get_edge("e1")

    node.set_attribute("date", date(2026, 11, 30))

    original_nodes = dict(graph.nodes_view)
    original_edges = dict(graph.edges_view)

    node_attributes = dict(node.attributes_view)
    edge_attributes = dict(edge.attributes_view)

    render_default_graph(graph, VisualizationConfig())

    assert dict(graph.nodes_view) == original_nodes
    assert dict(graph.edges_view) == original_edges
    assert dict(node.attributes_view) == node_attributes
    assert dict(edge.attributes_view) == edge_attributes
    assert type(node.attributes_view["date"]) is date
    assert graph.directed is True


def test_renderer_returns_same_result_for_same_input(graph):
    config = VisualizationConfig()

    first = render_default_graph(graph, config)
    second = render_default_graph(graph, config)

    assert first == second


@pytest.mark.parametrize("invalid_graph", [
    None,
    {},
    [],
    "graph",
])
def test_renderer_rejects_invalid_graph(invalid_graph):
    with pytest.raises(TypeError):
        render_default_graph(
            invalid_graph, VisualizationConfig()
        )


@pytest.mark.parametrize("invalid_config", [
    None,
    {},
    [],
    "config",
])
def test_renderer_rejects_invalid_configuration(
    graph, invalid_config
):
    with pytest.raises(TypeError):
        render_default_graph(graph, invalid_config)


# Plugin test implementations


class StubConfigurableVisualizer(ConfigurableVisualizerPlugin):

    def configure(self):
        return VisualizationConfig(
            node=NodeStyle(color="#365427"),
            node_label=LabelStyle(attribute="name"),
        )


class StubCustomVisualizer(VisualizerPlugin):

    def render(self, graph):
        return f"<div>Nodes: {len(graph.nodes_view)}</div>"


class StubOverriddenVisualizer(ConfigurableVisualizerPlugin):

    def configure(self):
        return VisualizationConfig()

    def render(self, graph):
        return "<div>Overridden visualization</div>"


# Plugin API tests


def test_configurable_visualizer_is_visualizer_plugin():
    plugin = StubConfigurableVisualizer()

    assert isinstance(plugin, VisualizerPlugin)


def test_configurable_visualizer_returns_configuration():
    plugin = StubConfigurableVisualizer()

    config = plugin.configure()

    assert isinstance(config, VisualizationConfig)
    assert config.node.color == "#365427"
    assert config.node_label.attribute == "name"


def test_configurable_visualizer_uses_default_renderer(graph):
    plugin = StubConfigurableVisualizer()

    expected = render_default_graph(
        graph, plugin.configure()
    )

    assert plugin.render(graph) == expected


def test_configurable_visualizer_returns_html_string(graph):
    plugin = StubConfigurableVisualizer()

    result = plugin.render(graph)

    assert isinstance(result, str)
    assert result.startswith("<div")


def test_configurable_visualizer_cannot_be_instantiated():
    with pytest.raises(TypeError):
        ConfigurableVisualizerPlugin()


def test_configurable_visualizer_requires_configure_method():

    class IncompleteVisualizer(ConfigurableVisualizerPlugin):
        pass

    with pytest.raises(TypeError):
        IncompleteVisualizer()


def test_configurable_visualizer_rejects_invalid_configuration(
    graph
):

    class InvalidVisualizer(ConfigurableVisualizerPlugin):

        def configure(self):
            return {}

    with pytest.raises(TypeError):
        InvalidVisualizer().render(graph)


def test_existing_visualizer_contract_is_preserved(graph):
    plugin = StubCustomVisualizer()

    assert isinstance(plugin, VisualizerPlugin)
    assert plugin.render(graph) == "<div>Nodes: 2</div>"


def test_configurable_visualizer_can_override_rendering(graph):
    plugin = StubOverriddenVisualizer()

    assert (
        plugin.render(graph)
        == "<div>Overridden visualization</div>"
    )


def test_custom_visualizer_does_not_require_configuration():
    plugin = StubCustomVisualizer()

    assert not hasattr(plugin, "configure")

@pytest.mark.parametrize(
    "value, expected",
    [
        (float("nan"), "nan"),
        (float("inf"), "inf"),
        (float("-inf"), "-inf"),
    ],
)
def test_renderer_serializes_non_finite_node_attributes(
    graph, value, expected
):
    graph.get_node("n1").set_attribute("value", value)

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    attributes = payload["graph"]["nodes"][0]["attributes"]

    assert attributes["value"] == expected


@pytest.mark.parametrize(
    "value, expected",
    [
        (float("nan"), "nan"),
        (float("inf"), "inf"),
        (float("-inf"), "-inf"),
    ],
)
def test_renderer_serializes_non_finite_edge_attributes(
    graph, value, expected
):
    graph.get_edge("e1").set_attribute("value", value)

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    attributes = payload["graph"]["edges"][0]["attributes"]

    assert attributes["value"] == expected


def test_renderer_preserves_original_non_finite_attributes(graph):
    from math import isnan

    node = graph.get_node("n1")
    edge = graph.get_edge("e1")

    node.set_attribute("value", float("nan"))
    edge.set_attribute("value", float("inf"))

    render_default_graph(graph, VisualizationConfig())

    assert type(node.attributes_view["value"]) is float
    assert isnan(node.attributes_view["value"])

    assert type(edge.attributes_view["value"]) is float
    assert edge.attributes_view["value"] == float("inf")


def test_renderer_preserves_finite_numeric_attributes(graph):
    node = graph.get_node("n1")

    node.set_attribute("integer", 42)
    node.set_attribute("decimal", 3.14)
    node.set_attribute("negative", -2.5)
    node.set_attribute("zero", 0.0)

    payload = extract_payload(
        render_default_graph(graph, VisualizationConfig())
    )

    attributes = payload["graph"]["nodes"][0]["attributes"]

    assert attributes["integer"] == 42
    assert type(attributes["integer"]) is int

    assert attributes["decimal"] == 3.14
    assert type(attributes["decimal"]) is float

    assert attributes["negative"] == -2.5
    assert attributes["zero"] == 0.0
    assert type(attributes["zero"]) is float

def test_renderer_serializes_default_interactions(graph):
    payload = extract_payload(
        render_default_graph(
            graph, VisualizationConfig()
        )
    )

    assert payload["config"]["interactions"] == {
        "pan": True,
        "zoom": True,
        "drag": True,
        "mouseover": True,
    }


def test_renderer_serializes_custom_interactions(graph):
    config = VisualizationConfig(
        interactions=InteractionConfig(
            pan=False,
            drag=False,
        )
    )

    payload = extract_payload(
        render_default_graph(graph, config)
    )

    assert payload["config"]["interactions"] == {
        "pan": False,
        "zoom": True,
        "drag": False,
        "mouseover": True,
    }

# Interaction strategy rendering tests


def test_renderer_omits_default_strategy_attribute(graph):
    html = render_default_graph(
        graph, VisualizationConfig()
    )

    parser = VisualizationHTMLParser()
    parser.feed(html)

    _, attributes = parser.elements[0]

    assert "data-interaction-strategy" not in attributes


def test_renderer_includes_custom_strategy_attribute(graph):
    config = VisualizationConfig(
        interaction_strategy="custom-click"
    )

    html = render_default_graph(graph, config)

    parser = VisualizationHTMLParser()
    parser.feed(html)

    _, attributes = parser.elements[0]

    assert (
        attributes["data-interaction-strategy"]
        == "custom-click"
    )


def test_renderer_serializes_interaction_strategy(graph):
    config = VisualizationConfig(
        interaction_strategy="custom-click"
    )

    payload = extract_payload(
        render_default_graph(graph, config)
    )

    assert (
        payload["config"]["interaction_strategy"]
        == "custom-click"
    )


def test_renderer_escapes_interaction_strategy(graph):
    strategy = 'custom" <example> &'

    config = VisualizationConfig(
        interaction_strategy=strategy
    )

    html = render_default_graph(graph, config)

    parser = VisualizationHTMLParser()
    parser.feed(html)

    assert len(parser.elements) == 1
    assert "<example>" not in html

    _, attributes = parser.elements[0]

    assert attributes["data-interaction-strategy"] == strategy


def test_configurable_visualizer_selects_interaction_strategy(graph):

    class CustomStrategyVisualizer(ConfigurableVisualizerPlugin):

        def configure(self):
            return VisualizationConfig(
                interaction_strategy="custom-click"
            )

    html = CustomStrategyVisualizer().render(graph)

    parser = VisualizationHTMLParser()
    parser.feed(html)

    _, attributes = parser.elements[0]

    assert (
        attributes["data-interaction-strategy"]
        == "custom-click"
    )