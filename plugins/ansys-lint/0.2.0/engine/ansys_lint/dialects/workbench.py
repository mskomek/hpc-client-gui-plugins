"""Public Workbench dialect facade."""

from .workbench_lint import lint as lint
from .workbench_support import (
    CONTAINER_DIALECTS as CONTAINER_DIALECTS,
    DRIVE_RE as DRIVE_RE,
    LANGUAGE_DIALECTS as LANGUAGE_DIALECTS,
    PROJECT_PATH_RE as PROJECT_PATH_RE,
    WB_COMMAND_NAMES as WB_COMMAND_NAMES,
    _container_from_call as _container_from_call,
    _normalize_wb_version as _normalize_wb_version,
    _receiver_name as _receiver_name,
    signature_score as signature_score,
    sniff_embedded_dialect as sniff_embedded_dialect,
)
