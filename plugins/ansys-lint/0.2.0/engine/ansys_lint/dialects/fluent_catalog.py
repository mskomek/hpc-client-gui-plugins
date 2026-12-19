"""Catalog-backed Fluent command and version data."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any

from ..model import Confidence, CoordMapper, Diagnostic, LintOptions, Severity
from ..sources import resolve as source
from ..textlines import LineIndex

DATA_DIR = Path(__file__).resolve().parent.parent / "data"
TUI_TOKEN_RE = re.compile(r"[/A-Za-z][\w/\-.]*")
SCHEME_COMMENT_RE = re.compile(r";")
SET_TUI_ARG_RE = re.compile(
    r"^(?P<major>\d{2})(?:[ .]?R?(?P<rev>\d))?$|^(?P<year>20\d{2})\s*[Rr](?P<rrev>\d)$"
)
WRITE_COMMANDS = (
    "/file/write-case",
    "/file/write-data",
    "/file/write-case-data",
    "/file/write-mesh",
)
EXPORT_PREFIX = "/file/export/"
SOLVE_COMMANDS = ("/solve/iterate", "/solve/dual-time-iterate")
READ_COMMANDS = (
    "/file/read-case",
    "/file/read-data",
    "/file/read-case-data",
    "/file/read-mesh",
)
@dataclass
class FluentContext:
    options: LintOptions
    version: str
    version_index: int
    supported: tuple[str, ...]
    file_path: str
    mapper: CoordMapper | None = None
    diagnostics: list[Diagnostic] = field(default_factory=list)
@lru_cache(maxsize=2)
def load_version_pack(data_dir: str | None = None) -> dict[str, Any]:
    path = Path(data_dir) / "fluent_versions.json" if data_dir else DATA_DIR / "fluent_versions.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
@lru_cache(maxsize=2)
def load_tui_catalog(data_dir: str | None = None) -> dict[str, Any]:
    path = Path(data_dir) / "fluent_tui.json" if data_dir else DATA_DIR / "fluent_tui.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
def supported_versions() -> tuple[str, ...]:
    return tuple(load_version_pack()["order"])
def default_version() -> str:
    return str(load_version_pack()["default_version"])
def normalize_set_tui_value(raw: str) -> str | None:
    """Map accepted spellings onto a pack version id ('25.2' style).

    Journals commonly quote the argument: /file/set-tui-version "25.2"
    """
    value = raw.strip().strip("\"'").lower()
    pack = load_version_pack()
    order: list[str] = list(pack["order"])
    if value in order:
        return value
    match = SET_TUI_ARG_RE.match(value.replace("-", " ").strip())
    if not match:
        return None
    if match.group("major"):
        candidate = f"{match.group('major')}.{match.group('rev') or '0'}"
        return candidate if candidate in order else None
    # "2025 R2" release spelling -> 25.2
    year = int(match.group("year"))
    rev = int(match.group("rrev"))
    candidate = f"{year - 2000}.{rev}"
    return candidate if candidate in order else None
def _version_index(version: str, ctx_pack: dict[str, Any]) -> int | None:
    try:
        return ctx_pack["order"].index(version)
    except ValueError:
        return None
def _add(
    ctx: FluentContext,
    lines: LineIndex,
    *,
    code: str,
    severity: Severity,
    message: str,
    line: int | None,
    column: int | None = None,
    end_line: int | None = None,
    explanation: str = "",
    suggested_fix: str = "",
    confidence: Confidence = Confidence.MEDIUM,
    is_heuristic: bool = True,
    source_id: str = "",
) -> None:
    line_out, col_out = line, column
    if ctx.mapper is not None and line is not None:
        line_out, col_out = ctx.mapper.map_line_col(line, column or 1)
        explanation = (explanation + " " + ctx.mapper.note).strip() if ctx.mapper.note else explanation
    diag = Diagnostic(
        code=code,
        severity=severity,
        message=message,
        line=line_out,
        column=col_out,
        end_line=end_line,
        confidence=confidence,
        product="fluent",
        dialect="fluent-journal",
        detected_version=ctx.version,
        supported_versions=ctx.supported,
        file_path=ctx.file_path,
        explanation=explanation,
        suggested_fix=suggested_fix,
        is_heuristic=is_heuristic,
    )
    if source_id:
        fields = source(source_id)
        diag.source_id = fields["source_id"]
        diag.source_url = fields["source_url"]
        diag.source_title = fields["source_title"]
    ctx.diagnostics.append(diag)
def _catalog_lookup(cmd: str) -> tuple[dict[str, Any] | None, str]:
    """Return (entry, matched_key). Handles partial menu paths."""
    catalog = load_tui_catalog()["commands"]
    if cmd in catalog:
        return catalog[cmd], cmd
    prefix = cmd + "/"
    for key in catalog:
        if key.startswith(prefix):
            return None, cmd  # valid partial menu navigation, not an entry
    return None, ""
