"""Public Fluent dialect facade."""

from __future__ import annotations

from ..model import CoordMapper, Diagnostic, LintOptions
from .fluent_catalog import (
    FluentContext as FluentContext,
    default_version as default_version,
    load_tui_catalog as load_tui_catalog,
    load_version_pack as load_version_pack,
    normalize_set_tui_value as normalize_set_tui_value,
    supported_versions as supported_versions,
)
from .fluent_parser import parse_journal_text as parse_journal_text


def lint(text: str, options: LintOptions, *, file_path: str = "", version: str | None = None,
         mapper: CoordMapper | None = None) -> list[Diagnostic]:
    """Run local syntax, command catalog, and portability checks on a journal."""
    return parse_journal_text(text, options, file_path=file_path, version=version, mapper=mapper)
