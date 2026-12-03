"""Generate declarative HTML for default graph visualization."""

import json
from dataclasses import asdict
from datetime import date
from html import escape
from collections.abc import Mapping
from math import isfinite

from .models import Graph
from .visualization import VisualizationConfig


def _serialize_date(value: object) -> str:
    """Convert date values to their ISO representation."""
    if isinstance(value, date):
        return value.isoformat()

    raise TypeError(
        f"Unsupported value type: {type(value).__name__}"
    )

def _serialize_attributes(
    attributes: Mapping[str, int | float | str | date],
) -> dict:
    """Prepare graph attributes for JSON serialization."""
    return {
        name: (
            str(value)
            if isinstance(value, float) and not isfinite(value)
            else value
        )
        for name, value in attributes.items()
    }

def _serialize_graph(graph: Graph) -> dict:
    """Convert the graph into a JSON-compatible structure."""
    return {
        "directed": graph.directed,
        "nodes": [
            {
                "id": node.id,
                "attributes": _serialize_attributes(
                    node.attributes_view
                ),
            }
            for node in graph.nodes_view.values()
        ],
        "edges": [
            {
                "id": edge.id,
                "source": edge.source,
                "target": edge.target,
                "attributes": _serialize_attributes(
                    edge.attributes_view
                ),
            }
            for edge in graph.edges_view.values()
        ],
    }


def render_default_graph(
    graph: Graph,
    config: VisualizationConfig,
) -> str:
    """Generate HTML containing graph data and visualization settings."""
    if not isinstance(graph, Graph):
        raise TypeError("graph must be a Graph")

    if not isinstance(config, VisualizationConfig):
        raise TypeError("config must be a VisualizationConfig")

    payload = {
        "graph": _serialize_graph(graph),
        "config": asdict(config),
    }

    serialized = json.dumps(
        payload,
        default=_serialize_date,
        ensure_ascii=False,
        allow_nan=False,
    )

    strategy_attribute = ""

    if config.interaction_strategy is not None:
        strategy_attribute = (
            ' data-interaction-strategy="'
            f'{escape(config.interaction_strategy, quote=True)}"'
        )

    return (
        '<div class="graf-lab-visualization" '
        f'data-visualization="{escape(serialized, quote=True)}"'
        f"{strategy_attribute}>"
        "</div>"
    )