"""Exercise the web entry points with the installed XML and Block plugins."""

from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from django.apps import apps
from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, SimpleTestCase, override_settings

from graf_lab_api.plugins import ConfigurableVisualizerPlugin, VisualizerPlugin
from graf_lab_api.visualization import VisualizationConfig
from graf_lab_block import BlockVisualizerPlugin
from graf_lab_core.workspace_manager import WorkspaceManager
from graf_lab_xml import XMLDataSourcePlugin


class BrokenVisualizer(VisualizerPlugin):
    def render(self, graph):
        raise ValueError("Rendering failed")


class CircleVisualizer(ConfigurableVisualizerPlugin):
    def configure(self):
        return VisualizationConfig()


@override_settings(ALLOWED_HOSTS=["testserver"])
class GraphLoaderTests(SimpleTestCase):
    def setUp(self):
        self.app = apps.get_app_config("graf_lab_web")
        for name, replacement in (
            ("manager", WorkspaceManager()),
            ("workspace_names", {}),
            ("workspace_visualizers", {}),
            ("upload_directory", TemporaryDirectory()),
        ):
            original = getattr(self.app, name)
            setattr(self.app, name, replacement)
            self.addCleanup(setattr, self.app, name, original)
        self.addCleanup(self.app.upload_directory.cleanup)
        self.sources = {"xml": XMLDataSourcePlugin()}
        self.visualizers = {"block": BlockVisualizerPlugin()}
        self.enterContext(patch("graf_lab_web.views.discover_data_sources", return_value=self.sources))
        self.enterContext(patch("graf_lab_web.views.discover_visualizers", return_value=self.visualizers))
        self.source_path = Path(self.app.upload_directory.name) / "people.xml"
        self.source_path.write_text('<people><person id="ana"><name>Ana</name><age>25</age></person></people>', encoding="utf-8")

    def load(self, **overrides):
        data = {"source": "xml", "visualizer": "block", "method": "path", "path": str(self.source_path)}
        data.update(overrides)
        return self.client.post("/load/", data)

    def test_initial_page_has_empty_canvas_and_discovered_choices(self):
        response = self.client.get("/")
        self.assertContains(response, "Prostor za vaše podatke")
        self.assertContains(response, '<option value="xml">XML</option>', html=True)
        self.assertIsNone(self.app.manager.active_workspace)

    def test_path_loading_creates_workspace_and_renders_graph(self):
        response = self.load()
        self.assertRedirects(response, "/")
        graph = self.app.manager.active_workspace.current_graph
        self.assertEqual(graph.get_node("ana").attributes_view["age"], 25)
        self.assertContains(self.client.get("/"), "data-visualization=")

    def test_upload_loading_keeps_source_available(self):
        uploaded = SimpleUploadedFile("upload.xml", self.source_path.read_bytes(), content_type="application/xml")
        response = self.load(method="upload", path="", file=uploaded)
        self.assertRedirects(response, "/")
        workspace = self.app.manager.active_workspace
        self.assertTrue(Path(workspace.parameters["path"]).is_file())
        self.assertEqual(self.app.workspace_names[workspace.id], "upload.xml")

    def test_missing_path_returns_form_error(self):
        response = self.load(path="")
        self.assertContains(response, "Unesite putanju do fajla.", status_code=400)
        self.assertIsNone(self.app.manager.active_workspace)

    def test_missing_upload_returns_form_error(self):
        response = self.load(method="upload")
        self.assertContains(response, "Izaberite fajl sa računara.", status_code=400)

    def test_unknown_plugin_cannot_create_workspace(self):
        response = self.load(source="missing")
        self.assertEqual(response.status_code, 400)
        self.assertEqual(len(self.app.manager.workspaces_view), 0)

    def test_invalid_xml_preserves_previous_workspace(self):
        self.load()
        previous = self.app.manager.active_workspace
        uploaded = SimpleUploadedFile("broken.xml", b"<broken>")
        with self.assertLogs("graf_lab_web.views", level="ERROR"):
            response = self.load(method="upload", file=uploaded)
        self.assertEqual(response.status_code, 400)
        self.assertIs(self.app.manager.active_workspace, previous)
        self.assertEqual(len(self.app.manager.workspaces_view), 1)
        self.assertEqual(list(Path(self.app.upload_directory.name).glob("*/broken.xml")), [])

    def test_failed_visualization_rolls_back_new_workspace(self):
        self.load()
        previous = self.app.manager.active_workspace
        self.visualizers["broken"] = BrokenVisualizer()
        with self.assertLogs("graf_lab_web.views", level="ERROR"):
            response = self.load(visualizer="broken")
        self.assertEqual(response.status_code, 400)
        self.assertIs(self.app.manager.active_workspace, previous)
        self.assertEqual(len(self.app.manager.workspaces_view), 1)

    def test_upload_cleanup_error_does_not_hide_loading_error(self):
        self.load()
        previous = self.app.manager.active_workspace
        uploaded = SimpleUploadedFile("broken.xml", b"<broken>")

        with patch("pathlib.Path.unlink", side_effect=PermissionError("File is busy")):
            with self.assertLogs("graf_lab_web.views", level="ERROR"):
                response = self.load(method="upload", file=uploaded)

        self.assertContains(response, "Učitavanje nije uspelo.", status_code=400)
        self.assertIs(self.app.manager.active_workspace, previous)

    def test_workspace_selection_restores_loaded_graph(self):
        self.load()
        first = self.app.manager.active_workspace
        first.search("Ana")
        self.load()
        response = self.client.post("/select/", {"workspace": first.id})
        self.assertRedirects(response, "/")
        self.assertIs(self.app.manager.active_workspace, first)
        self.assertEqual(first.query_history, (("search", "Ana"),))

    def test_missing_workspace_keeps_current_selection(self):
        self.load()
        previous = self.app.manager.active_workspace
        response = self.client.post("/select/", {"workspace": "missing"})
        self.assertEqual(response.status_code, 400)
        self.assertIs(self.app.manager.active_workspace, previous)

    def test_closing_inactive_workspace_preserves_active_graph(self):
        self.load()
        first = self.app.manager.active_workspace
        self.load()
        active = self.app.manager.active_workspace

        response = self.client.post("/close/", {"workspace": first.id})

        self.assertRedirects(response, "/")
        self.assertIs(self.app.manager.active_workspace, active)
        self.assertNotIn(first.id, self.app.manager.workspaces_view)
        self.assertNotIn(first.id, self.app.workspace_names)
        self.assertNotIn(first.id, self.app.workspace_visualizers)

    def test_closing_active_workspace_selects_another(self):
        self.load()
        first = self.app.manager.active_workspace
        first.search("Ana")
        self.load()
        active = self.app.manager.active_workspace

        response = self.client.post("/close/", {"workspace": active.id})

        self.assertRedirects(response, "/")
        self.assertIs(self.app.manager.active_workspace, first)
        self.assertEqual(first.query_history, (("search", "Ana"),))

    def test_closing_last_workspace_returns_empty_canvas(self):
        self.load()
        workspace = self.app.manager.active_workspace

        response = self.client.post("/close/", {"workspace": workspace.id}, follow=True)

        self.assertIsNone(self.app.manager.active_workspace)
        self.assertContains(response, "Prostor za vaše podatke")
        self.assertNotContains(response, 'id="bird-view"')
        self.assertEqual(self.app.workspace_names, {})
        self.assertEqual(self.app.workspace_visualizers, {})

    def test_closing_unknown_workspace_preserves_current_selection(self):
        self.load()
        active = self.app.manager.active_workspace
        response = self.client.post("/close/", {"workspace": "missing"})
        self.assertContains(response, "Izabrani radni prostor ne postoji.", status_code=400)
        self.assertIs(self.app.manager.active_workspace, active)

    def test_closing_workspace_requires_post_and_csrf(self):
        self.load()
        self.assertEqual(self.client.get("/close/").status_code, 405)
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/close/", {}).status_code, 403)
        self.assertEqual(len(self.app.manager.workspaces_view), 1)

    def test_missing_visualizer_keeps_previous_choice(self):
        self.load()
        workspace = self.app.manager.active_workspace
        response = self.client.post("/visualizer/", {"visualizer": "missing"})
        self.assertEqual(response.status_code, 400)
        self.assertEqual(self.app.workspace_visualizers[workspace.id], "block")

    def test_changing_visualizer_preserves_workspace_graph(self):
        self.load()
        workspace = self.app.manager.active_workspace
        graph = workspace.current_graph
        self.visualizers["circle"] = CircleVisualizer()

        response = self.client.post("/visualizer/", {"visualizer": "circle"}, follow=True)

        self.assertEqual(response.status_code, 200)
        self.assertIs(self.app.manager.active_workspace, workspace)
        self.assertIs(workspace.current_graph, graph)
        self.assertEqual(self.app.workspace_visualizers[workspace.id], "circle")
        self.assertContains(response, 'id="fit-graph"')
        self.assertContains(response, 'id="graph-spacing"')

    def test_no_plugins_shows_installation_message(self):
        self.sources.clear()
        self.visualizers.clear()
        self.assertContains(self.client.get("/"), "Za učitavanje instalirajte")

    def test_plugin_discovery_error_is_visible(self):
        with patch("graf_lab_web.views.discover_data_sources", side_effect=RuntimeError("bad registration")):
            with self.assertLogs("graf_lab_web.views", level="ERROR"):
                response = self.client.get("/")
        self.assertContains(response, "Pluginovi nisu dostupni")

    def test_loading_requires_post_and_csrf(self):
        self.assertEqual(self.client.get("/load/").status_code, 405)
        client = Client(enforce_csrf_checks=True)
        self.assertEqual(client.post("/load/", {}).status_code, 403)

    def test_user_controlled_filename_is_escaped(self):
        uploaded = SimpleUploadedFile('<script>alert(1)</script>.xml', self.source_path.read_bytes())
        response = self.load(method="upload", file=uploaded)
        self.assertEqual(response.status_code, 302)
        response = self.client.get("/")
        self.assertNotContains(response, "<script>alert(1)</script>")
