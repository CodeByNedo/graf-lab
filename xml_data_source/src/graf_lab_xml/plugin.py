"""Load XML documents through the shared data source interface."""

from collections.abc import Mapping
from xml.etree import ElementTree

from graf_lab_api.models import Graph
from graf_lab_api.plugins import DataSourcePlugin

from .parser import parse_graph


class XMLDataSourcePlugin(DataSourcePlugin):
    """Read a file and map its XML structure to a directed graph."""

    def load(self, parameters: Mapping[str, str]) -> Graph:
        """Load the XML file specified by the required path parameter."""
        path = parameters.get("path", "")
        if not path.strip():
            raise ValueError("Parameter 'path' is required")

        try:
            root = ElementTree.parse(path).getroot()
        except (OSError, ElementTree.ParseError) as error:
            raise ValueError(f"Could not read XML file '{path}': {error}") from error

        return parse_graph(root)
