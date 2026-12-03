"""Map XML elements to graph nodes, attributes and references."""

from collections import Counter
from datetime import date
from math import isfinite
import re
from uuid import uuid4
from xml.etree.ElementTree import Element

from graf_lab_api.models import Edge, Graph, Node
from graf_lab_api.models.node import AttributeValue


_NUMBER = re.compile(r"[+-]?(?:0|[1-9][0-9]*)(?:\.[0-9]+)?(?:[eE][+-]?[0-9]+)?")
_DATE = re.compile(r"[0-9]{4}-[0-9]{2}-[0-9]{2}")


def _parse_value(text: str) -> AttributeValue:
    """Infer scalar types while preserving leading zeros and invalid dates."""
    value = text.strip()

    if _NUMBER.fullmatch(value):
        if not any(character in value for character in ".eE"):
            return int(value)
        number = float(value)
        if isfinite(number):
            return number

    if _DATE.fullmatch(value):
        try:
            return date.fromisoformat(value)
        except ValueError:
            pass

    return value


def _collect_ids(root: Element) -> set[str]:
    """Validate identifiers and reference elements before building the graph."""
    identifiers: set[str] = set()

    for element in root.iter():
        if "ref" in element.attrib:
            if not element.attrib["ref"].strip():
                raise ValueError("XML reference must not be empty")
            if (
                element is root
                or len(element.attrib) != 1
                or len(element)
                or (element.text or "").strip()
            ):
                raise ValueError("Reference elements must contain only a ref attribute")

        if "id" in element.attrib:
            identifier = element.attrib["id"].strip()
            if not identifier:
                raise ValueError("XML ID must not be empty")
            if identifier in identifiers:
                raise ValueError(f"Duplicate XML ID: '{identifier}'")
            identifiers.add(identifier)

    return identifiers


def _create_node(element: Element, reserved_ids: set[str]) -> Node:
    """Create a node with typed XML attributes and its direct text content."""
    identifier = element.get("id", "").strip()
    if not identifier:
        identifier = str(uuid4())
        while identifier in reserved_ids:
            identifier = str(uuid4())
    reserved_ids.add(identifier)

    attributes = {
        name: _parse_value(value)
        for name, value in element.attrib.items()
        if name != "id"
    }
    attributes["@tag"] = element.tag

    text_parts = [element.text or ""]
    text_parts.extend(child.tail or "" for child in element)
    text = " ".join(part.strip() for part in text_parts if part.strip())
    if text or not len(element):
        attributes["@text"] = _parse_value(text)

    return Node(id=identifier, attributes=attributes)


def parse_graph(root: Element) -> Graph:
    """Build nodes first, then resolve structural edges and ID references."""
    reserved_ids = _collect_ids(root)
    graph = Graph()
    pending_edges: list[Edge] = []
    pending_elements: list[tuple[Element, Node | None]] = [(root, None)]

    while pending_elements:
        element, parent = pending_elements.pop()

        if "ref" in element.attrib:
            if parent is None:
                raise ValueError("The root element cannot be a reference")
            pending_edges.append(Edge(
                source=parent.id,
                target=element.attrib["ref"].strip(),
                attributes={"label": element.tag},
            ))
            continue

        node = _create_node(element, reserved_ids)
        graph.add_node(node)
        if parent is not None:
            pending_edges.append(Edge(
                source=parent.id, target=node.id, attributes={"label": element.tag}
            ))

        child_counts = Counter(child.tag for child in element)
        child_nodes = []
        for child in element:
            is_attribute = (
                not len(child)
                and not child.attrib
                and child_counts[child.tag] == 1
                and child.tag not in node.attributes_view
            )
            if is_attribute:
                node.set_attribute(child.tag, _parse_value(child.text or ""))
            else:
                child_nodes.append((child, node))

        pending_elements.extend(reversed(child_nodes))

    for edge in pending_edges:
        if edge.target not in graph.nodes_view:
            raise ValueError(f"Unknown XML reference: '{edge.target}'")
        graph.add_edge(edge)

    return graph
