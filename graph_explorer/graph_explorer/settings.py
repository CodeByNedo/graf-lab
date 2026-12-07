"""Settings for running Graf Lab locally with one user."""

import os
from importlib.resources import files


SECRET_KEY = os.environ.get("DJANGO_SECRET_KEY", "django-insecure-graf-lab-local-development")
DEBUG = True
ALLOWED_HOSTS = ["localhost", "127.0.0.1", "[::1]"]

INSTALLED_APPS = [
    "django.contrib.staticfiles",
    "graf_lab_web.apps.GraphExplorerConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]
ROOT_URLCONF = "graph_explorer.urls"
TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": ["django.template.context_processors.request"]},
}]
WSGI_APPLICATION = "graph_explorer.wsgi.application"
LANGUAGE_CODE = "sr-latn"
TIME_ZONE = "Europe/Belgrade"
USE_TZ = True
STATIC_URL = "static/"
STATICFILES_DIRS = [files("graf_lab_core") / "static"]
