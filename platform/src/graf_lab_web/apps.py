from tempfile import TemporaryDirectory
from threading import RLock

from django.apps import AppConfig

from graf_lab_core.workspace_manager import WorkspaceManager


class GraphExplorerConfig(AppConfig):
    name = "graf_lab_web"

    def ready(self):
        self.manager = WorkspaceManager()
        self.workspace_names: dict[str, str] = {}
        self.workspace_visualizers: dict[str, str] = {}
        self.lock = RLock()
        # Uploaded sources remain available for the lifetime of the local app.
        self.upload_directory = TemporaryDirectory(prefix="graf-lab-uploads-")
