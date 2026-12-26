"""Small lazy wx panel for the HPC Client GUI host."""

from __future__ import annotations


def build_page(parent=None, initial_paths=None):
    import wx

    from .api import lint_paths
    from .model import LintOptions

    panel = wx.Panel(parent)
    paths = list(initial_paths or [])
    output = wx.TextCtrl(panel, style=wx.TE_MULTILINE | wx.TE_READONLY)
    choose = wx.Button(panel, label="Open journals")
    lint_button = wx.Button(panel, label="Lint selected files")
    buttons = wx.BoxSizer(wx.HORIZONTAL)
    buttons.Add(choose, 0, wx.RIGHT, panel.FromDIP(8))
    buttons.Add(lint_button)
    layout = wx.BoxSizer(wx.VERTICAL)
    layout.Add(buttons, 0, wx.ALL, panel.FromDIP(8))
    layout.Add(output, 1, wx.EXPAND | wx.LEFT | wx.RIGHT | wx.BOTTOM, panel.FromDIP(8))
    panel.SetSizer(layout)

    def open_files(_event):
        dialog = wx.FileDialog(panel, "Select ANSYS journals", wildcard="All files|*.*",
                               style=wx.FD_OPEN | wx.FD_FILE_MUST_EXIST | wx.FD_MULTIPLE)
        if dialog.ShowModal() == wx.ID_OK:
            paths[:] = dialog.GetPaths()
        dialog.Destroy()

    def lint_files(_event):
        if not paths:
            output.SetValue("Select one or more local files first.")
            return
        result = lint_paths(paths, LintOptions())
        rows = []
        for file_result in result.files:
            for diagnostic in file_result.sorted_diagnostics():
                rows.append(f"{file_result.file_path}:{diagnostic.line}: "
                            f"{diagnostic.severity.value} {diagnostic.code} {diagnostic.message}")
        output.SetValue("\n".join(rows) if rows else "No findings.")

    choose.Bind(wx.EVT_BUTTON, open_files)
    lint_button.Bind(wx.EVT_BUTTON, lint_files)
    return panel
