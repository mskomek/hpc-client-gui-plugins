"""Stable, offline linter API used by the CLI, GUI, and plugin loader."""

from __future__ import annotations

from .model import (
    ENGINE_VERSION,
    Confidence,
    Diagnostic,
    ExecMode,
    FileResult,
    LintOptions,
    Severity,
    Strictness,
    TargetOS,
)

__version__ = ENGINE_VERSION
PLUGIN_ID = "org.hpcclient.ansyslint"
PLUGIN_VERSION = "0.4.0"
ENGINE_ENTRYPOINT = "engine/ansys_lint/__init__.py"

__all__ = [
    "ENGINE_VERSION", "__version__", "PLUGIN_ID", "PLUGIN_VERSION", "ENGINE_ENTRYPOINT",
    "Confidence", "Diagnostic", "ExecMode", "FileResult", "LintOptions", "Severity",
    "Strictness", "TargetOS", "detect",
    "lint_file", "lint_paths", "lint_text", "SUPPORTED_SUFFIXES", "create_plugin", "main",
]


def __getattr__(name: str):
    if name in {"lint_file", "lint_paths", "lint_text", "SUPPORTED_SUFFIXES"}:
        from . import api
        return getattr(api, name)
    if name == "detect":
        from .detection import detect
        return detect
    if name == "main":
        from .cli import main
        return main
    raise AttributeError(name)


def _host_page(parent=None, initial_paths=None):
    """Load the wx adapter only when an HPC host explicitly opens the tool."""
    from .wx_page import build_page

    return build_page(parent=parent, initial_paths=initial_paths)


def create_plugin() -> dict:
    """Plugin API v2 descriptor consumed by HPC Client GUI's trusted loader."""
    return {
        "id": PLUGIN_ID,
        "title": "ANSYS Journal Studio",
        "description": "Offline ANSYS journal and script linting with a wxPython studio.",
        "page_factory": _host_page,
        "cli": "ansys_journal_studio.cli",
    }
