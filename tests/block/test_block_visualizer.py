from datetime import date
from html import unescape
import json
import re

import pytest

from graf_lab_api.models import Edge, Graph, Node
from graf_lab_api.plugins import ConfigurableVisualizerPlugin
from graf_lab_api.visualization import NodeStyle
from graf_lab_block import BlockVisualizerPlugin
from graf_lab_core.plugin_manager import discover_visualizers


def test_block_configuration():
    plugin = BlockVisualizerPlugin()
    assert isinstance(plugin, ConfigurableVisualizerPlugin)
    config = plugin.configure()
    assert config.node.shape == "rectangle"
    assert config.node.show_attributes is True
    assert config.node_label.attribute == "name"


def test_block_plugin_is_discoverable():
    assert isinstance(discover_visualizers()["block"], BlockVisualizerPlugin)


@pytest.mark.parametrize("directed", [True, False])
def test_render_preserves_graph_and_typed_attributes(directed):
    graph = Graph(directed=directed)
    graph.add_node(Node(id="A", attributes={
        "name": '<Ana & "Marko">', "age": 25, "height": 1.75,
        "birthday": date(2001, 1, 2),
    }))
    graph.add_node(Node(id="B"))
    graph.add_edge(Edge(id="AB", source="A", target="B"))
    plugin = BlockVisualizerPlugin()

    html = plugin.render(graph)

    payload = json.loads(unescape(re.search(r'data-visualization="([^"]*)"', html).group(1)))
    assert payload["graph"]["directed"] is directed
    assert payload["graph"]["nodes"][0]["attributes"]["name"] == '<Ana & "Marko">'
    assert payload["graph"]["nodes"][0]["attributes"]["birthday"] == "2001-01-02"
    assert payload["config"]["node"]["show_attributes"] is True
    assert graph.get_node("A").attributes_view["birthday"] == date(2001, 1, 2)
    assert set(graph.edges_view) == {"AB"}
    assert plugin.render(graph) == html


def test_render_empty_graph():
    html = BlockVisualizerPlugin().render(Graph())
    assert "graf-lab-visualization" in html


def test_existing_node_styles_hide_attributes_by_default():
    assert NodeStyle().show_attributes is False
    assert NodeStyle(shape="rectangle").show_attributes is False


@pytest.mark.parametrize("value", [None, "yes", 1])
def test_attribute_visibility_requires_boolean(value):
    with pytest.raises(ValueError, match="Attribute visibility"):
        NodeStyle(show_attributes=value)
