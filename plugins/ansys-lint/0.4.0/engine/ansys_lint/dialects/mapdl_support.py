"""Catalog, tokenization, and diagnostic helpers for the MAPDL linter."""

from __future__ import annotations

import ast
import json
import re
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path

from ..model import Confidence, Diagnostic, LintOptions, Severity
from ..sources import resolve as source
from ..textlines import LineIndex

DATA_DIR = Path(__file__).resolve().parent.parent / "data"

TOKEN_RE = re.compile(r"^[/~*A-Za-z][\w/\-.]*")
LABEL_RE = re.compile(r"^:[A-Za-z_][\w\-]*")
PATH_COMMANDS = ("/INPUT", "CDREAD", "PARRES", "*USE")
OUTPUT_COMMANDS = ("SAVE", "CDWRITE", "*CFOPEN", "*MWRITE", "PARSAV")
PROCESSOR_PRETTY = {
    "prep7": "/PREP7",
    "solution": "/SOLUTION",
    "post1": "/POST1",
    "post26": "/POST26",
}


@lru_cache(maxsize=2)
def load_catalog(data_dir: str | None = None) -> dict:
    path = Path(data_dir) / "mapdl_commands.json" if data_dir else DATA_DIR / "mapdl_commands.json"
    with path.open("r", encoding="utf-8") as handle:
        return json.load(handle)


@dataclass
class MapdlContext:
    options: LintOptions
    file_path: str
    diagnostics: list[Diagnostic] = field(default_factory=list)
    processor: str | None = None
    saw_model_or_load: bool = False
    saw_solve: bool = False
    saw_output: bool = False


def add(
    ctx: MapdlContext,
    lines: LineIndex,
    *,
    code: str,
    severity: Severity,
    message: str,
    line: int | None,
    column: int | None = None,
    explanation: str = "",
    suggested_fix: str = "",
    confidence: Confidence = Confidence.MEDIUM,
    is_heuristic: bool = True,
    source_id: str = "",
) -> None:
    diagnostic = Diagnostic(
        code=code,
        severity=severity,
        message=message,
        line=line,
        column=column,
        product="mapdl",
        dialect="mapdl",
        detected_version=ctx.options.target_version,
        file_path=ctx.file_path,
        explanation=explanation,
        suggested_fix=suggested_fix,
        confidence=confidence,
        is_heuristic=is_heuristic,
    )
    if source_id:
        fields = source(source_id)
        diagnostic.source_id = fields["source_id"]
        diagnostic.source_url = fields["source_url"]
        diagnostic.source_title = fields["source_title"]
    ctx.diagnostics.append(diagnostic)


def split_statements(line: str) -> list[str]:
    """Split a physical line on the APDL '$' statement separator."""
    parts: list[str] = []
    buf: list[str] = []
    in_quote = False
    quote = ""
    for ch in line:
        if in_quote:
            buf.append(ch)
            if ch == quote:
                in_quote = False
            continue
        if ch in "'\"":
            in_quote = True
            quote = ch
            buf.append(ch)
            continue
        if ch == "$":
            parts.append("".join(buf))
            buf = []
            continue
        buf.append(ch)
    parts.append("".join(buf))
    return parts


def strip_comment(statement: str) -> str:
    """Remove trailing '! comment' outside quotes."""
    out: list[str] = []
    in_quote = False
    quote = ""
    for ch in statement:
        if in_quote:
            out.append(ch)
            if ch == quote:
                in_quote = False
            continue
        if ch in "'\"":
            in_quote = True
            quote = ch
            out.append(ch)
            continue
        if ch == "!":
            break
        out.append(ch)
    return "".join(out).rstrip()


def check_python_block(
    ctx: MapdlContext,
    lines: LineIndex,
    code_lines: list[tuple[int, str]],
) -> None:
    body = "\n".join(text for _line, text in code_lines)
    if not body.strip():
        return
    try:
        ast.parse(body)
    except SyntaxError as exc:
        first_line = code_lines[0][0]
        inner_line = first_line + (exc.lineno or 1) - 1
        add(
            ctx,
            lines,
            code="PYTHON_SYNTAX_ERROR",
            severity=Severity.ERROR,
            message=f"Embedded Python block has a syntax error: {exc.msg}",
            line=inner_line,
            column=(exc.offset or 1),
            explanation="Content between *PYTHON and *ENDPY must parse as Python.",
            suggested_fix="Fix the Python syntax inside the embedded block.",
            confidence=Confidence.HIGH,
            is_heuristic=False,
        )
