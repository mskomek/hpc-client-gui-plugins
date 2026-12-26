# Changelog

## 0.3.0

- Added Fluent linter version-boundary rules for releases 24.2 through 26.1 and fixed the exported host panel in `wx_page.py`.
- Added standalone-app MAPDL literal lint and `SAVE`/`RESUME` serialization for evidenced filename and extension fields.
- Expanded the standalone application GUI through W01–W05, W14, and W16.
- The standalone application includes 7,211 command records, 5,786 documented records, 157 complete signatures, and 63 commands renderable from shipped defaults. Its evidence coverage includes 14 ANSYS products × 4 releases (24.2, 25.1, 25.2, and 26.1), plus PyAnsys API evidence.
- Real ANSYS execution was not performed: runtime status is `NOT_RUN`.

## 0.2.0

- Consolidated the offline ANSYS linter as a standalone Python package.
- Added the wxPython editor, dockable project and diagnostics panes, bilingual labels, and Plugin API v2 payload export.
