"""Contracts for plugins used by the Graf Lab platform."""

from abc import ABC, abstractmethod
from collections.abc import Mapping

from .models import Graph
from .visualization import VisualizationConfig
from .rendering import render_default_graph

class DataSourcePlugin(ABC):
    """Load graph data from a source supported by the plugin."""

    @abstractmethod
    def load(self, parameters: Mapping[str, str]) -> Graph:
        """Read the source using plugin-specific parameters and return its graph."""
        raise NotImplementedError


class VisualizerPlugin(ABC):
    """Convert a graph to content that the web application can display."""

    @abstractmethod
    def render(self, graph: Graph) -> str:
        """Return the HTML representation of the supplied graph."""
        raise NotImplementedError

class ConfigurableVisualizerPlugin(VisualizerPlugin):
    """Base contract for visualizers using default platform rendering."""

    @abstractmethod
    def configure(self) -> VisualizationConfig:
        """Return the configuration of the default visualization."""
        raise NotImplementedError

    def render(self, graph: Graph) -> str:
        """Render the graph using the default visualization."""
        return render_default_graph(
            graph,
            self.configure(),
        )