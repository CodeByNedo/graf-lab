from dataclasses import FrozenInstanceError

import pytest

from graf_lab_api.visualization import (
    NodeStyle,
    EdgeStyle,
    LabelStyle,
    VisualizationConfig,
    InteractionConfig
)


# NodeStyle tests


def test_node_style_default_values():
    style = NodeStyle()

    assert style.shape == "circle"
    assert style.color == "#3498db"
    assert style.size == 20.0


def test_node_style_custom_values():
    style = NodeStyle(
        shape="rectangle",
        color="#ff0000",
        size=30
    )

    assert style.shape == "rectangle"
    assert style.color == "#ff0000"
    assert style.size == 30


@pytest.mark.parametrize("shape", [
    "triangle",
    "unknown",
    "",
    None,
])
def test_node_style_rejects_invalid_shape(shape):
    with pytest.raises(ValueError):
        NodeStyle(shape=shape)


@pytest.mark.parametrize("color", [
    "",
    "   ",
    None,
    123,
])
def test_node_style_rejects_invalid_color(color):
    with pytest.raises(ValueError):
        NodeStyle(color=color)


@pytest.mark.parametrize("size", [
    0,
    -1,
    -20.5,
    float("inf"),
    float("-inf"),
    float("nan"),
    "20",
    None,
    True,
])
def test_node_style_rejects_invalid_size(size):
    with pytest.raises(ValueError):
        NodeStyle(size=size)


def test_node_style_is_immutable():
    style = NodeStyle()

    with pytest.raises(FrozenInstanceError):
        style.color = "#ff0000"


# EdgeStyle tests


def test_edge_style_default_values():
    style = EdgeStyle()

    assert style.color == "#555555"
    assert style.width == 1.5


def test_edge_style_custom_values():
    style = EdgeStyle(
        color="#000000",
        width=3
    )

    assert style.color == "#000000"
    assert style.width == 3


@pytest.mark.parametrize("color", [
    "",
    "   ",
    None,
    123,
])
def test_edge_style_rejects_invalid_color(color):
    with pytest.raises(ValueError):
        EdgeStyle(color=color)


@pytest.mark.parametrize("width", [
    0,
    -1,
    -2.5,
    float("inf"),
    float("-inf"),
    float("nan"),
    "2",
    None,
    True,
])
def test_edge_style_rejects_invalid_width(width):
    with pytest.raises(ValueError):
        EdgeStyle(width=width)


def test_edge_style_is_immutable():
    style = EdgeStyle()

    with pytest.raises(FrozenInstanceError):
        style.width = 5


# LabelStyle tests


def test_label_style_default_values():
    style = LabelStyle()

    assert style.visible is True
    assert style.attribute is None
    assert style.color == "#333333"
    assert style.font_size == 12.0


def test_label_style_custom_values():
    style = LabelStyle(
        visible=True,
        attribute="name",
        color="#ffffff",
        font_size=16
    )

    assert style.visible is True
    assert style.attribute == "name"
    assert style.color == "#ffffff"
    assert style.font_size == 16


def test_label_style_can_be_hidden():
    style = LabelStyle(visible=False)

    assert style.visible is False


def test_label_style_accepts_none_attribute():
    style = LabelStyle(attribute=None)

    assert style.attribute is None


def test_label_style_accepts_attribute_with_spaces():
    style = LabelStyle(attribute="first name")

    assert style.attribute == "first name"


@pytest.mark.parametrize("visible", [
    0,
    1,
    "true",
    None,
])
def test_label_style_rejects_invalid_visibility(visible):
    with pytest.raises(ValueError):
        LabelStyle(visible=visible)


@pytest.mark.parametrize("attribute", [
    "",
    "   ",
    123,
    True,
])
def test_label_style_rejects_invalid_attribute(attribute):
    with pytest.raises(ValueError):
        LabelStyle(attribute=attribute)


@pytest.mark.parametrize("color", [
    "",
    "   ",
    None,
    123,
])
def test_label_style_rejects_invalid_color(color):
    with pytest.raises(ValueError):
        LabelStyle(color=color)


@pytest.mark.parametrize("font_size", [
    0,
    -1,
    -12.5,
    float("inf"),
    float("-inf"),
    float("nan"),
    "12",
    None,
    True,
])
def test_label_style_rejects_invalid_font_size(font_size):
    with pytest.raises(ValueError):
        LabelStyle(font_size=font_size)


def test_label_style_is_immutable():
    style = LabelStyle()

    with pytest.raises(FrozenInstanceError):
        style.visible = False


# VisualizationConfig tests


def test_visualization_config_default_values():
    config = VisualizationConfig()

    assert config.node == NodeStyle()
    assert config.edge == EdgeStyle()
    assert config.node_label == LabelStyle()
    assert config.edge_label == LabelStyle(visible=False)


def test_visualization_config_custom_values():
    node = NodeStyle(
        shape="rectangle",
        color="#ff0000",
        size=30
    )

    edge = EdgeStyle(
        color="#000000",
        width=3
    )

    node_label = LabelStyle(
        attribute="name",
        font_size=16
    )

    edge_label = LabelStyle(
        visible=True,
        attribute="relationship"
    )

    config = VisualizationConfig(
        node=node,
        edge=edge,
        node_label=node_label,
        edge_label=edge_label
    )

    assert config.node is node
    assert config.edge is edge
    assert config.node_label is node_label
    assert config.edge_label is edge_label


def test_visualization_config_supports_partial_configuration():
    config = VisualizationConfig(
        node=NodeStyle(color="#ff0000")
    )

    assert config.node.color == "#ff0000"
    assert config.edge == EdgeStyle()
    assert config.node_label == LabelStyle()
    assert config.edge_label == LabelStyle(visible=False)


def test_visualization_config_default_instances_are_independent():
    first = VisualizationConfig()
    second = VisualizationConfig()

    assert first.node is not second.node
    assert first.edge is not second.edge
    assert first.node_label is not second.node_label
    assert first.edge_label is not second.edge_label


def test_visualization_config_node_and_edge_labels_are_independent():
    config = VisualizationConfig(
        node_label=LabelStyle(attribute="name"),
        edge_label=LabelStyle(
            visible=True,
            attribute="weight"
        )
    )

    assert config.node_label.attribute == "name"
    assert config.edge_label.attribute == "weight"
    assert config.node_label is not config.edge_label


@pytest.mark.parametrize("field_name", [
    "node",
    "edge",
    "node_label",
    "edge_label",
])
@pytest.mark.parametrize("value", [
    None,
    {},
    "invalid",
])
def test_visualization_config_rejects_invalid_components(
    field_name, value
):
    with pytest.raises(TypeError):
        VisualizationConfig(**{field_name: value})


def test_visualization_config_is_immutable():
    config = VisualizationConfig()

    with pytest.raises(FrozenInstanceError):
        config.node = NodeStyle(size=50)


def test_visualization_config_nested_styles_are_immutable():
    config = VisualizationConfig()

    with pytest.raises(FrozenInstanceError):
        config.node.size = 50


def test_visualization_configs_with_same_values_are_equal():
    first = VisualizationConfig()
    second = VisualizationConfig()

    assert first == second


def test_visualization_configs_with_different_values_are_not_equal():
    first = VisualizationConfig()

    second = VisualizationConfig(
        node=NodeStyle(size=50)
    )

    assert first != second

# InteractionConfig tests


def test_interaction_config_default_values():
    config = InteractionConfig()

    assert config.pan is True
    assert config.zoom is True
    assert config.drag is True
    assert config.mouseover is True


def test_interaction_config_custom_values():
    config = InteractionConfig(
        pan=False,
        zoom=True,
        drag=False,
        mouseover=True,
    )

    assert config.pan is False
    assert config.zoom is True
    assert config.drag is False
    assert config.mouseover is True


def test_interaction_config_supports_partial_configuration():
    config = InteractionConfig(drag=False)

    assert config.pan is True
    assert config.zoom is True
    assert config.drag is False
    assert config.mouseover is True


def test_interaction_config_can_disable_all_interactions():
    config = InteractionConfig(
        pan=False,
        zoom=False,
        drag=False,
        mouseover=False,
    )

    assert config.pan is False
    assert config.zoom is False
    assert config.drag is False
    assert config.mouseover is False


@pytest.mark.parametrize("field_name", [
    "pan",
    "zoom",
    "drag",
    "mouseover",
])
@pytest.mark.parametrize("value", [
    None,
    0,
    1,
    "true",
    "false",
    [],
])
def test_interaction_config_rejects_invalid_values(
    field_name, value
):
    with pytest.raises(ValueError):
        InteractionConfig(**{field_name: value})


def test_interaction_config_is_immutable():
    config = InteractionConfig()

    with pytest.raises(FrozenInstanceError):
        config.drag = False


def test_visualization_config_has_default_interactions():
    config = VisualizationConfig()

    assert config.interactions == InteractionConfig()


def test_visualization_config_accepts_custom_interactions():
    interactions = InteractionConfig(
        drag=False,
        zoom=False,
    )

    config = VisualizationConfig(
        interactions=interactions
    )

    assert config.interactions is interactions


@pytest.mark.parametrize("value", [
    None,
    {},
    "invalid",
    True,
])
def test_visualization_config_rejects_invalid_interactions(
    value
):
    with pytest.raises(TypeError):
        VisualizationConfig(interactions=value)


def test_visualization_config_interactions_are_independent():
    first = VisualizationConfig()
    second = VisualizationConfig()

    assert first.interactions is not second.interactions


def test_visualization_config_interactions_are_immutable():
    config = VisualizationConfig()

    with pytest.raises(FrozenInstanceError):
        config.interactions.zoom = False

# Interaction strategy tests


def test_visualization_config_has_no_default_strategy():
    config = VisualizationConfig()

    assert config.interaction_strategy is None


def test_visualization_config_accepts_custom_strategy():
    config = VisualizationConfig(
        interaction_strategy="custom-click"
    )

    assert config.interaction_strategy == "custom-click"


@pytest.mark.parametrize("strategy", [
    "",
    "   ",
    123,
    True,
    [],
    {},
])
def test_visualization_config_rejects_invalid_strategy(strategy):
    with pytest.raises(ValueError):
        VisualizationConfig(interaction_strategy=strategy)


def test_visualization_config_strategy_is_immutable():
    config = VisualizationConfig(
        interaction_strategy="custom-click"
    )

    with pytest.raises(FrozenInstanceError):
        config.interaction_strategy = "another-strategy"