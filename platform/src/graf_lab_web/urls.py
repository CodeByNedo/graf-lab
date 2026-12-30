from django.urls import path

from . import views


app_name = "graf_lab_web"
urlpatterns = [
    path("", views.index, name="index"),
    path("load/", views.load_graph, name="load"),
    path("select/", views.select_workspace, name="select"),
    path("close/", views.close_workspace, name="close"),
    path("visualizer/", views.change_visualizer, name="visualizer"),
]
