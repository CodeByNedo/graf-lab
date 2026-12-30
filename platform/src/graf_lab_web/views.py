"""Translate web requests into calls to the existing Core and plugins."""

import logging
from pathlib import Path
from tempfile import mkdtemp

from django.apps import apps
from django.shortcuts import redirect, render
from django.utils.text import get_valid_filename
from django.views.decorators.http import require_GET, require_POST

from graf_lab_core.plugin_manager import discover_data_sources, discover_visualizers

from .forms import LoadGraphForm


logger = logging.getLogger(__name__)


def _render_page(request, app, sources, visualizers, *, form=None, error="", status=200):
    """Render the app shell and the active workspace, including form errors."""
    workspace = app.manager.active_workspace
    html = ""
    if workspace is not None:
        try:
            html = visualizers[app.workspace_visualizers[workspace.id]].render(workspace.current_graph)
        except Exception:
            logger.exception("Could not render the active workspace")
            error = error or "Prikaz grafa nije dostupan. Proverite instalirani vizualizator."

    return render(request, "graf_lab/index.html", {
        "form": form if form is not None else LoadGraphForm(
            sources=sources, visualizers=visualizers
        ),
        "sources": sources,
        "visualizers": visualizers,
        "workspace": workspace,
        "workspace_name": app.workspace_names.get(workspace.id, "") if workspace else "",
        "selected_visualizer": (
            app.workspace_visualizers.get(workspace.id, "") if workspace else ""
        ),
        "workspaces": [
            {"id": item.id, "name": app.workspace_names[item.id]}
            for item in app.manager.workspaces_view.values()
        ],
        "graph_html": html,
        "node_count": len(workspace.current_graph.nodes_view) if workspace else 0,
        "edge_count": len(workspace.current_graph.edges_view) if workspace else 0,
        "error": error,
        "open_dialog": form is not None,
    }, status=status)


def _discover_plugins():
    """Discover both plugin types and report registration errors to the page."""
    try:
        return discover_data_sources(), discover_visualizers(), ""
    except Exception:
        logger.exception("Plugin discovery failed")
        return {}, {}, "Pluginovi nisu dostupni. Proverite instalaciju i registracije."


@require_GET
def index(request):
    app = apps.get_app_config("graf_lab_web")
    sources, visualizers, error = _discover_plugins()
    with app.lock:
        return _render_page(request, app, sources, visualizers, error=error)


@require_POST
def load_graph(request):
    app = apps.get_app_config("graf_lab_web")
    sources, visualizers, error = _discover_plugins()
    form = LoadGraphForm(
        request.POST, request.FILES, sources=sources, visualizers=visualizers
    )
    with app.lock:
        if not form.is_valid() or error:
            return _render_page(
                request, app, sources, visualizers,
                form=form, error=error, status=400,
            )

        previous = app.manager.active_workspace
        workspace = None
        upload_path = None
        try:
            path = Path(form.cleaned_data["path"]).expanduser()
            display_name = path.name
            if form.cleaned_data["method"] == "upload":
                uploaded = form.cleaned_data["file"]
                filename = "source" + Path(get_valid_filename(uploaded.name)).suffix
                upload_path = Path(mkdtemp(dir=app.upload_directory.name)) / filename
                with upload_path.open("wb") as destination:
                    for chunk in uploaded.chunks():
                        destination.write(chunk)
                path = upload_path
                display_name = uploaded.name

            workspace = app.manager.create_workspace(
                sources[form.cleaned_data["source"]], {"path": str(path)}
            )
            visualizers[form.cleaned_data["visualizer"]].render(workspace.current_graph)
            app.workspace_names[workspace.id] = display_name
            app.workspace_visualizers[workspace.id] = form.cleaned_data["visualizer"]
        except Exception as exception:
            logger.exception("Graph loading failed")
            if workspace is not None:
                app.manager.delete_workspace(workspace.id)
            if previous is not None:
                app.manager.select_workspace(previous.id)
            if upload_path is not None:
                try:
                    upload_path.unlink(missing_ok=True)
                    upload_path.parent.rmdir()
                except OSError:
                    logger.exception("Could not remove a rejected upload")
            form.add_error(None, f"Učitavanje nije uspelo. {exception}")
            return _render_page(
                request, app, sources, visualizers, form=form, status=400
            )

    return redirect("graf_lab_web:index")


@require_POST
def select_workspace(request):
    app = apps.get_app_config("graf_lab_web")
    sources, visualizers, error = _discover_plugins()
    with app.lock:
        if error:
            return _render_page(request, app, sources, visualizers, error=error, status=400)
        try:
            app.manager.select_workspace(request.POST.get("workspace", ""))
        except ValueError:
            return _render_page(
                request, app, sources, visualizers,
                error="Izabrani radni prostor ne postoji.", status=400,
            )
    return redirect("graf_lab_web:index")


@require_POST
def close_workspace(request):
    app = apps.get_app_config("graf_lab_web")
    workspace_id = request.POST.get("workspace", "")
    with app.lock:
        try:
            app.manager.delete_workspace(workspace_id)
        except ValueError:
            sources, visualizers, error = _discover_plugins()
            return _render_page(
                request, app, sources, visualizers,
                error=error or "Izabrani radni prostor ne postoji.", status=400,
            )
        app.workspace_names.pop(workspace_id, None)
        app.workspace_visualizers.pop(workspace_id, None)
    return redirect("graf_lab_web:index")


@require_POST
def change_visualizer(request):
    app = apps.get_app_config("graf_lab_web")
    sources, visualizers, error = _discover_plugins()
    with app.lock:
        if error:
            return _render_page(request, app, sources, visualizers, error=error, status=400)
        workspace = app.manager.active_workspace
        name = request.POST.get("visualizer", "")
        if workspace is None or name not in visualizers:
            return _render_page(
                request, app, sources, visualizers,
                error="Izaberite dostupan graf i vizualizator.", status=400,
            )
        try:
            visualizers[name].render(workspace.current_graph)
        except Exception:
            logger.exception("Visualizer change failed")
            return _render_page(
                request, app, sources, visualizers,
                error="Izabrani vizualizator nije uspeo da prikaže graf.", status=400,
            )
        app.workspace_visualizers[workspace.id] = name
    return redirect("graf_lab_web:index")
