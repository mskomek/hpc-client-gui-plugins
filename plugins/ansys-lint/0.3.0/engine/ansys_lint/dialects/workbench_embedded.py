"""Coordinate mapping and syntax helpers for Workbench embedded payloads."""

from __future__ import annotations

import ast

from ..model import Confidence, CoordMapper, Diagnostic, LintOptions, Severity
from ..rules_common import scan_path_literal
from ..textlines import LineIndex


def mapped_mapdl(content: str, opts: LintOptions, mapper: CoordMapper, file_path: str) -> list[Diagnostic]:
    from . import mapdl as mapdl_module

    raw = mapdl_module.lint(content, opts, file_path=file_path)
    mapped: list[Diagnostic] = []
    note = f" {mapper.note}" if mapper.note else ""
    for diag in raw:
        new_line = new_col = None
        if diag.line is not None:
            new_line, new_col = mapper.map_line_col(diag.line, diag.column or 1)
        mapped.append(
            Diagnostic(
                code=diag.code,
                severity=diag.severity,
                message=(diag.message + note).strip(),
                line=new_line,
                column=new_col,
                end_line=diag.end_line,
                end_column=diag.end_column,
                confidence=diag.confidence,
                product=diag.product,
                dialect=diag.dialect,
                detected_version=diag.detected_version,
                supported_versions=diag.supported_versions,
                file_path=diag.file_path,
                explanation=diag.explanation,
                suggested_fix=diag.suggested_fix,
                source_id=diag.source_id,
                source_url=diag.source_url,
                source_title=diag.source_title,
                is_heuristic=diag.is_heuristic,
            )
        )
    return mapped


def lint_python_snippet(
    content: str,
    opts: LintOptions,
    path: str,
    product_for: str,
    mapper: CoordMapper | None,
) -> list[Diagnostic]:
    """Honest structural-only check for embedded Python payloads.

    Generic Python syntax validation NEVER proves Mechanical/SpaceClaim/
    AEDT API validity - documented limitation, see docs/coverage.md.
    """
    result: list[Diagnostic] = []
    try:
        ast.parse(content)
    except SyntaxError as exc:
        inner_line, inner_col = exc.lineno or 1, exc.offset or 1
        out_line, out_col = (
            mapper.map_line_col(inner_line, inner_col) if mapper else (inner_line, inner_col)
        )
        note = f" {mapper.note}" if mapper and mapper.note else ""
        result.append(
            Diagnostic(
                code="PYTHON_SYNTAX_ERROR",
                severity=Severity.ERROR,
                message=f"Embedded Python has a syntax error: {exc.msg}{note}".strip(),
                line=out_line,
                column=out_col,
                product=product_for,
                dialect="python",
                detected_version=opts.target_version,
                file_path=path,
                explanation="The payload passed to SendCommand does not parse as Python.",
                suggested_fix="Fix the Python syntax inside the command string.",
                confidence=Confidence.HIGH,
                is_heuristic=False,
            )
        )
    # portability scan over plain string constants inside the snippet
    snippet_lines = LineIndex(content)
    for node in ast.walk(ast.parse(content) if content.strip() else ast.Module(body=[], type_ignores=[])):
        if isinstance(node, ast.Constant) and isinstance(node.value, str):
            for finding in scan_path_literal(
                node.value,
                target_os=opts.target_os,
                line=node.lineno or 1,
                column=node.col_offset + 1,
                label="string literal",
            ):
                out_line, out_col = (
                    mapper.map_line_col(node.lineno or 1, node.col_offset + 1)
                    if mapper
                    else (node.lineno or 1, node.col_offset + 1)
                )
                result.append(
                    Diagnostic(
                        code=finding.code,
                        severity=finding.severity,
                        message=finding.message,
                        line=out_line,
                        column=out_col,
                        product=product_for,
                        dialect="python",
                        detected_version=opts.target_version,
                        file_path=path,
                        explanation=finding.explanation,
                        suggested_fix=finding.suggested_fix,
                        confidence=finding.confidence,
                        is_heuristic=finding.is_heuristic,
                    )
                )
    del snippet_lines
    return result
