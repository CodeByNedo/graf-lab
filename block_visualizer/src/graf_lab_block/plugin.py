"""Configure the shared renderer for graph nodes with visible attributes."""

from graf_lab_api.plugins import ConfigurableVisualizerPlugin
from graf_lab_api.visualization import LabelStyle, NodeStyle, VisualizationConfig


class BlockVisualizerPlugin(ConfigurableVisualizerPlugin):
    """Display each node as a block containing its name and attributes."""

    def configure(self) -> VisualizationConfig:
        return VisualizationConfig(
            node=NodeStyle(shape="rectangle", color="#dceafa", show_attributes=True),
            node_label=LabelStyle(attribute="name", font_size=14),
        )
