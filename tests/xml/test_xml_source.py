from datetime import date

import pytest

from graf_lab_xml import XMLDataSourcePlugin


def load_xml(tmp_path, text):
    path = tmp_path / "example.xml"
    path.write_text(text, encoding="utf-8")
    return XMLDataSourcePlugin().load({"path": str(path)})


def test_documented_mapping_and_forward_references(tmp_path):
    graph = load_xml(tmp_path, """
        <people>
            <person id="ana">
                <name>Ana</name><age>25</age>
                <phone>00111</phone><phone>00222</phone>
                <friend ref="marko"/>
            </person>
            <person id="marko">
                <name>Marko</name><age>30</age><friend ref="ana"/>
            </person>
        </people>
    """)

    assert graph.directed is True
    assert len(graph.nodes_view) == 5
    assert len(graph.edges_view) == 6
    assert graph.get_node("ana").attributes_view["age"] == 25
    assert graph.get_node("marko").attributes_view["name"] == "Marko"
    phones = [
        node.attributes_view["@text"] for node in graph.nodes_view.values()
        if node.attributes_view["@tag"] == "phone"
    ]
    assert phones == ["00111", "00222"]
    references = {
        (edge.source, edge.target) for edge in graph.edges_view.values()
        if edge.attributes_view["label"] == "friend"
    }
    assert references == {("ana", "marko"), ("marko", "ana")}


@pytest.mark.parametrize("value, expected", [
    ("25", 25), ("-12", -12), ("0.5", 0.5), ("1e3", 1000.0),
    ("2026-12-03", date(2026, 12, 3)), ("2026-02-30", "2026-02-30"),
    ("00123", "00123"), ("00.5", "00.5"), ("true", "true"),
    ("false", "false"), ("", ""), ("  Ana  ", "Ana"),
    ("1e999", "1e999"),
])
def test_scalar_types(tmp_path, value, expected):
    graph = load_xml(tmp_path, f'<item id="item"><value>{value}</value></item>')
    actual = graph.get_node("item").attributes_view["value"]
    assert actual == expected
    assert type(actual) is type(expected)


def test_xml_attributes_and_name_collision(tmp_path):
    graph = load_xml(tmp_path, '<item id="item" name="Original" age="25"><name>Child</name></item>')
    node = graph.get_node("item")
    assert node.attributes_view["name"] == "Original"
    assert node.attributes_view["age"] == 25
    child = next(node for node in graph.nodes_view.values() if node.id != "item")
    assert child.attributes_view["@text"] == "Child"


def test_empty_root_and_mixed_text(tmp_path):
    empty = load_xml(tmp_path, '<empty/>')
    assert len(empty.nodes_view) == 1
    assert next(iter(empty.nodes_view.values())).attributes_view["@text"] == ""
    graph = load_xml(tmp_path, '<p id="p">Before <b>inside</b> after</p>')
    assert graph.get_node("p").attributes_view["@text"] == "Before after"
    assert graph.get_node("p").attributes_view["b"] == "inside"


def test_namespaces_remain_distinct(tmp_path):
    graph = load_xml(tmp_path, '<root xmlns:a="urn:a" xmlns:b="urn:b"><a:name>A</a:name><b:name>B</b:name></root>')
    node = next(iter(graph.nodes_view.values()))
    assert node.attributes_view["{urn:a}name"] == "A"
    assert node.attributes_view["{urn:b}name"] == "B"


@pytest.mark.parametrize("text, message", [
    ('<root><a id="x"/><b id="x"/></root>', "Duplicate XML ID"),
    ('<root id=" "/>', "XML ID must not be empty"),
    ('<root><friend ref="missing"/></root>', "Unknown XML reference"),
    ('<root><friend ref=""/></root>', "reference must not be empty"),
    ('<root ref="x"/>', "Reference elements"),
    ('<root><friend ref="x" id="y"/></root>', "Reference elements"),
    ('<root><friend ref="x">text</friend></root>', "Reference elements"),
    ('<root><friend ref="x"><child/></friend></root>', "Reference elements"),
    ('<broken>', "Could not read XML file"),
])
def test_invalid_documents(tmp_path, text, message):
    with pytest.raises(ValueError, match=message):
        load_xml(tmp_path, text)


def test_missing_path_and_unreadable_file(tmp_path):
    plugin = XMLDataSourcePlugin()
    with pytest.raises(ValueError, match="Parameter 'path' is required"):
        plugin.load({})
    with pytest.raises(ValueError, match="Could not read XML file"):
        plugin.load({"path": str(tmp_path / "missing.xml")})
