"""Workbench dialect signatures and embedded language resolution."""
from __future__ import annotations

import ast
import re

from ..embedded import keyword_args, positional_strings
from ..model import Confidence

WB_COMMAND_NAMES = frozenset(
    {
        "GetTemplate",
        "CreateSystem",
        "GetSystem",
        "GetContainer",
        "Update",
        "Save",
        "Edit",
        "Exit",
        "SendCommand",
        "SetScriptVersion",
    }
)
CONTAINER_DIALECTS: tuple[tuple[str, str], ...] = (
    ("fluent", "fluent"),
    ("cfd-post", "ccl"),
    ("cfdpost", "ccl"),
    ("cfx", "ccl"),
    ("turbo", "ccl"),
    ("mechanical apdl", "mapdl"),
    ("apdl", "mapdl"),
    ("mechanical", "mechanical"),
    ("mesh", "jscript-meshing"),
    ("design model", "dm-jscript"),
    ("aqwa", "aqwa-jscript"),
    ("spaceclaim", "spaceclaim"),
    ("discovery", "spaceclaim"),
    ("engineering data", "jscript-generic"),
)
LANGUAGE_DIALECTS: dict[str, str] = {
    "python": "python-explicit",
    "jscript": "jscript-explicit",
    "javascript": "jscript-explicit",
    "apdl": "mapdl",
    "mapdl": "mapdl",
    "ccl": "ccl",
    "tui": "fluent",
    "fluent tui": "fluent",
    "scheme": "fluent",
}
PROJECT_PATH_RE = ".wbpj"
DRIVE_RE = re.compile(r"[A-Za-z]:[\\/]")
def sniff_embedded_dialect(content: str) -> tuple[str, Confidence]:
    """Signature-based fallback when neither Language nor container helps."""
    stripped = content.strip()
    if not stripped:
        return "unknown", Confidence.LOW
    lines = [line.strip() for line in stripped.splitlines() if line.strip()]
    first = lines[0]

    # CCL object headers or END terminators.
    ccl_header = 0
    for line in lines[:30]:
        if line.upper() == "END":
            ccl_header += 1
        elif ":" in line and "=" not in line and not line.startswith(">") and len(line) < 80:
            ccl_header += 1
    if ccl_header >= 2:
        return "ccl", Confidence.HIGH

    # APDL vs Fluent TUI disambiguation.
    # APDL processors are single ALL-UPPERCASE slash tokens (/PREP7);
    # TUI commands are lowercase multi-segment paths (/file/read-case).
    apdl_slash = sum(1 for line in lines[:40] if re.fullmatch(r"/[A-Z0-9]+", line))
    tui_paths = sum(
        1 for line in lines[:20]
        if re.match(r"^/[a-z][a-z0-9\-]*(/[a-z0-9\-]+)+", line)
    )
    if "set-tui-version" in stripped[:400]:
        return "fluent", Confidence.HIGH
    apdl_plain = 0
    for line in lines[:40]:
        token = line.split(",")[0].split()[0] if line.split() else ""
        if token.isupper() and 2 <= len(token) <= 10 and token.replace("_", "").isalpha():
            apdl_plain += 1
    if apdl_slash >= 1 or apdl_plain >= 2:
        if tui_paths == 0 or apdl_slash + apdl_plain > tui_paths * 3:
            return "mapdl", Confidence.MEDIUM
    if tui_paths >= 1:
        return "fluent", Confidence.HIGH

    # Scheme: starts with a paren and is parenthesis heavy.
    if first.startswith("("):
        parens = stripped.count("(") + stripped.count(")")
        if parens >= 4:
            return "fluent", Confidence.MEDIUM  # scheme handled by fluent parser

    if "agb." in stripped:
        return "dm-jscript", Confidence.HIGH
    if "ExtAPI" in stripped or "DataModel" in stripped:
        return "mechanical", Confidence.HIGH
    if "oDesktop" in stripped or "oProject" in stripped:
        return "aedt", Confidence.MEDIUM
    python_hints = sum(
        1 for line in lines[:20]
        if line.startswith(("def ", "import ", "from ", "print(", "#"))
    )
    if python_hints >= 1:
        return "generic-python", Confidence.MEDIUM
    jscript_hints = sum(
        1 for line in lines[:20]
        if line.startswith(("var ", "function ")) or line.endswith(";")
    )
    if jscript_hints >= 2:
        return "jscript-generic", Confidence.MEDIUM
    return "unknown", Confidence.LOW
def _container_from_call(node: ast.Call) -> str | None:
    """Extract template/system/container label from WB factory calls."""
    kwargs = keyword_args(node)
    for key in ("Template", "Name"):
        value = kwargs.get(key)
        if isinstance(value, ast.Constant) and isinstance(value.value, str):
            return value.value
    for arg in positional_strings(node):
        return arg.value
    return None
def _receiver_name(node: ast.Call) -> str | None:
    func = node.func
    if isinstance(func, ast.Attribute):
        base = func.value
        while isinstance(base, ast.Attribute):
            base = base.value
        if isinstance(base, ast.Name):
            return base.id
    return None
def _normalize_wb_version(raw: str) -> str | None:
    parts = raw.strip().split(".")
    if len(parts) == 2 and all(p.isdigit() for p in parts):
        return f"{parts[0]}.{parts[1]}"
    return None
def signature_score(file_name: str, text: str) -> tuple[float, list[str]]:
    """Detector support: how Workbench-like is this text?"""
    score = 0.0
    evidence: list[str] = []
    lowered_ext = file_name.lower()
    if lowered_ext.endswith(".wbjn"):
        score += 0.55
        evidence.append("extension .wbjn")
    hit = False
    for name in WB_COMMAND_NAMES:
        if re.search(rf"\b{name}\s*\(", text):
            hit = True
            evidence.append(f"calls {name}(")
    if hit:
        score += 0.35
    if "SetScriptVersion" in text:
        score += 0.1
    if re.search(r"\bsendcommand\s*\(", text, re.IGNORECASE) and not hit:
        score += 0.15
        evidence.append("SendCommand( present")
    return min(score, 0.99), evidence
