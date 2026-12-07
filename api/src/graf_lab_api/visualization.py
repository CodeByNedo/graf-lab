"""Configuration models for graph visualization."""

from dataclasses import dataclass, field
from math import isfinite
from typing import Literal


def _validate_positive_number(value: float, name: str) -> None:
    """Ensure that a configuration value is positive and finite."""
    if (
        type(value) not in (int, float)
        or not isfinite(value)
        or value <= 0
    ):
        raise ValueError(f"{name} must be a positive finite number")


def _validate_color(value: str) -> None:
    """Ensure that a color value is a non-empty string."""
    if not isinstance(value, str) or not value.strip():
        raise ValueError("Color must be a non-empty string")


@dataclass(frozen=True)
class NodeStyle:
    """Define the default appearance of graph nodes."""

    shape: Literal["circle", "rectangle"] = "circle"
    color: str = "#3498db"
    size: float = 20.0
    show_attributes: bool = False

    def __post_init__(self):
        if self.shape not in ("circle", "rectangle"):
            raise ValueError("Unsupported node shape")

        _validate_color(self.color)
        _validate_positive_number(self.size, "Node size")
        if type(self.show_attributes) is not bool:
            raise ValueError("Attribute visibility must be a boolean")


@dataclass(frozen=True)
class EdgeStyle:
    """Define the default appearance of graph edges."""

    color: str = "#555555"
    width: float = 1.5

    def __post_init__(self):
        _validate_color(self.color)
        _validate_positive_number(self.width, "Edge width")


@dataclass(frozen=True)
class LabelStyle:
    """Define the appearance and content of graph labels."""

    visible: bool = True
    attribute: str | None = None
    color: str = "#333333"
    font_size: float = 12.0

    def __post_init__(self):
        if type(self.visible) is not bool:
            raise ValueError("Label visibility must be a boolean")

        if self.attribute is not None and (
            not isinstance(self.attribute, str)
            or not self.attribute.strip()
        ):
            raise ValueError(
                "Label attribute must be a non-empty string or None"
            )

        _validate_color(self.color)
        _validate_positive_number(self.font_size, "Font size")

@dataclass(frozen=True)
class InteractionConfig:
    """Configure the default graph interactions."""

    pan: bool = True
    zoom: bool = True
    drag: bool = True
    mouseover: bool = True

    def __post_init__(self):
        for name in ("pan", "zoom", "drag", "mouseover"):
            if type(getattr(self, name)) is not bool:
                raise ValueError(f"{name} must be a boolean")

@dataclass(frozen=True)
class VisualizationConfig:
    """Combine the configuration of a graph visualization."""

    node: NodeStyle = field(default_factory=NodeStyle)
    edge: EdgeStyle = field(default_factory=EdgeStyle)
    node_label: LabelStyle = field(default_factory=LabelStyle)
    edge_label: LabelStyle = field(
        default_factory=lambda: LabelStyle(visible=False)
    )
    interactions: InteractionConfig = field(
        default_factory=InteractionConfig
    )
    interaction_strategy: str | None = None

    def __post_init__(self):
        if not isinstance(self.node, NodeStyle):
            raise TypeError("node must be a NodeStyle")

        if not isinstance(self.edge, EdgeStyle):
            raise TypeError("edge must be an EdgeStyle")

        if not isinstance(self.node_label, LabelStyle):
            raise TypeError("node_label must be a LabelStyle")

        if not isinstance(self.edge_label, LabelStyle):
            raise TypeError("edge_label must be a LabelStyle")

        if not isinstance(self.interactions, InteractionConfig):
            raise TypeError(
                "interactions must be an InteractionConfig"
            )
        if self.interaction_strategy is not None and (
            not isinstance(self.interaction_strategy, str)
            or not self.interaction_strategy.strip()
        ):
            raise ValueError(
                "Interaction strategy must be a non-empty string or None"
            )
