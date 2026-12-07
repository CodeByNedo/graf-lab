"""Command-line entry point for the Graf Lab web application."""

import os
import sys

from django.core.management import execute_from_command_line


if __name__ == "__main__":
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "graph_explorer.settings")
    execute_from_command_line(sys.argv)
