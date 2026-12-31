"""Version availability checks for curated Fluent TUI commands."""
from __future__ import annotations

from typing import Any

from ..model import Confidence, Severity
from ..textlines import LineIndex
from .fluent_catalog import FluentContext, _add, load_tui_catalog


def check_catalog_availability(
    ctx: FluentContext,
    lines: LineIndex,
    command: str,
    entry: dict[str, Any],
    order: list[str],
    line: int,
) -> None:
    """Report a curated TUI path used outside its documented release range."""
    introduced = entry.get("introduced")
    removed = entry.get("removed")
    replaced_by = entry.get("replaced_by")
    source_id = str(entry.get("availability_source_id") or load_tui_catalog()["source_id"])

    if introduced is not None and introduced in order:
        intro_idx = order.index(introduced)
        if ctx.version_index < intro_idx:
            _add(
                ctx,
                lines,
                code="FLUENT_TUI_ADDED_LATER",
                severity=Severity.WARNING,
                message=f"'{command}' was introduced in {introduced} but the journal targets {ctx.version}.",
                line=line,
                explanation="The selected version pack does not provide this command yet.",
                suggested_fix=(
                    f"Target {introduced} or later via /file/set-tui-version, "
                    f"or avoid '{command}'."
                ),
                confidence=Confidence.HIGH,
                is_heuristic=False,
                source_id=source_id,
            )
    if removed is not None and removed in order:
        removed_idx = order.index(removed)
        if ctx.version_index >= removed_idx:
            fix = (
                f"Use '{replaced_by}' instead."
                if replaced_by
                else "Check the migration manual for the replacement."
            )
            _add(
                ctx,
                lines,
                code="FLUENT_TUI_REMOVED",
                severity=Severity.ERROR,
                message=f"'{command}' was removed in {removed} (journal targets {ctx.version}).",
                line=line,
                explanation="The selected version pack marks this command as removed.",
                suggested_fix=fix,
                confidence=Confidence.HIGH,
                is_heuristic=False,
                source_id=source_id,
            )
