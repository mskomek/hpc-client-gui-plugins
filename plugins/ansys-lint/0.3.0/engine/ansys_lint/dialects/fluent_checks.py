"""Focused Fluent scheme and iteration checks."""
from __future__ import annotations

from ..model import Confidence, Severity
from ..textlines import LineIndex
from .fluent_catalog import FluentContext, _add

def _check_scheme_block(ctx: FluentContext, block: str, start_line: int, lines: LineIndex) -> None:
    lowered = block.lower()
    if "(system " in lowered:
        line_offset = block.lower().index("(system ")
        inner_line = block.count("\n", 0, line_offset) + 1
        _add(
            ctx,
            lines,
            code="SECURITY_EXTERNAL_PROCESS",
            severity=Severity.WARNING,
            message="Scheme '(system ...)' call executes an external program.",
            line=start_line + inner_line - 1,
            explanation=(
                "Scheme system calls hand arbitrary commands to the OS shell; on HPC "
                "compute nodes this is fragile and potentially unsafe."
            ),
            suggested_fix="Avoid shell-outs in batch journals; use TUI/file commands instead.",
            confidence=Confidence.HIGH,
            is_heuristic=False,
        )
def _check_iteration_count(ctx: FluentContext, lines: LineIndex, cmd: str, rest: str, line: int) -> None:
    args = rest.split()
    if not args:
        return
    candidate = args[-1] if cmd == "/solve/dual-time-iterate" and len(args) > 1 else args[0]
    if not candidate.isdigit():
        return
    count = int(candidate)
    if count > 200000:
        _add(
            ctx,
            lines,
            code="HPC_EXCESSIVE_ITERATIONS",
            severity=Severity.INFO,
            message=f"'{cmd} {count}' requests a very large iteration/time-step count.",
            line=line,
            column=1,
            explanation=(
                "Very large static iteration counts multiply wall-time and core-hours; "
                "confirm the number is intentional and covered by the job time limit."
            ),
            suggested_fix="Verify the requested count against the job walltime and convergence needs.",
            confidence=Confidence.LOW,
            is_heuristic=True,
        )
