"""Demo screenshots of the main window on the simulated rig, dark and light.

Usage: python tools/screenshots.py OUT_FOLDER
Runs a full simulated spinorama, processes it, and saves the window in both themes, plus one
picture of a guided step (laying the speaker on its side).
"""

from __future__ import annotations

import os
import sys
import tempfile
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
_FONTS = Path(os.environ.get("WINDIR", r"C:\Windows")) / "Fonts"
if _FONTS.is_dir():
    os.environ.setdefault("QT_QPA_FONTDIR", str(_FONTS))

from PySide6.QtCore import QCoreApplication, QSettings  # noqa: E402
from PySide6.QtWidgets import QApplication  # noqa: E402

from spinscan import theme  # noqa: E402
from spinscan.measure.run import LAY_STEP  # noqa: E402
from spinscan.ui import gc_guard  # noqa: E402
from spinscan.ui.main_window import MainWindow  # noqa: E402


def pump(until, seconds: float = 120.0) -> None:
    import time

    end = time.monotonic() + seconds
    while not until():
        QCoreApplication.processEvents()
        time.sleep(0.01)
        if time.monotonic() > end:
            raise TimeoutError("timed out")


def main(out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    app = QApplication.instance() or QApplication([])
    theme.setup(app, "dark")
    gc_guard.install()  # as in the app: Python clean-up only on the UI thread
    tmp = Path(tempfile.mkdtemp())
    w = MainWindow(QSettings(str(tmp / "s.ini"), QSettings.Format.IniFormat))
    w.runs_folder = tmp / "runs"
    w.setup_panel.name.setText("Demo2Way")
    w.resize(1600, 960)
    w.show()
    pump(lambda: True, 0.1)
    w.connect_simulated()
    w.start()
    shot_step = {}

    def answer() -> bool:
        if w.run_panel.prompt.isVisible():
            if w.run_panel.prompt_title.text().startswith("Lay") and not shot_step:
                for mode in ("dark", "light"):
                    w.set_theme_mode(mode)
                    pump(lambda: True, 0.2)
                    for _ in range(20):
                        QCoreApplication.processEvents()
                    w.grab().save(str(out / f"guided_step_{mode}.png"))
                w.set_theme_mode("dark")
                shot_step["done"] = True
            w.run_panel.continue_button.click()
        return w._worker is None

    pump(answer)
    w.process()
    pump(lambda: w.result is not None)
    for mode in ("dark", "light"):
        w.set_theme_mode(mode)
        for dock in ("spinorama", "polar", "angles"):
            w.docks[dock].raise_()
            w.docks["results"].raise_()
            for _ in range(30):
                QCoreApplication.processEvents()
            w.grab().save(str(out / f"{dock}_{mode}.png"))
    print("saved to", out, "(step shot:", bool(shot_step), ")")
    _ = LAY_STEP
    w.close()


if __name__ == "__main__":
    main(Path(sys.argv[1] if len(sys.argv) > 1 else "docs/images"))
