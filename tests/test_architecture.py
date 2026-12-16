"""core, devices and measure stay free of Qt, so Speaker Design Suite can take them in as they are."""

import ast
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "spinscan"
QT_FREE = ("core", "devices", "measure")


def imports(path: Path) -> set[str]:
    tree = ast.parse(path.read_text(encoding="utf-8"))
    names = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            names |= {a.name for a in node.names}
        elif isinstance(node, ast.ImportFrom) and node.module:
            names.add(node.module)
    return names


def test_core_devices_and_measure_never_import_qt_or_the_ui():
    for package in QT_FREE:
        for path in (SRC / package).rglob("*.py"):
            for name in imports(path):
                assert not name.startswith(("PySide6", "pyqtgraph", "spinscan.ui")), f"{path.name} imports {name}"
