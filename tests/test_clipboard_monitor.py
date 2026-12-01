import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from core.clipboard_monitor import ClipboardCoordinateMonitor


def test_clipboard_monitor_emits_only_valid_new_coordinates():
    app = QApplication.instance() or QApplication([])
    clipboard = app.clipboard()
    monitor = ClipboardCoordinateMonitor(clipboard)
    received = []
    unchanged = []
    monitor.position_copied.connect(received.append)
    monitor.position_unchanged.connect(lambda: unchanged.append(True))

    clipboard.setText("ordinary unrelated clipboard text")
    app.processEvents()
    assert received == []

    valid = "88,879.526, 288,696.110, 21,112.882"
    clipboard.setText(valid)
    app.processEvents()
    assert len(received) == 1
    assert received[0].x == 88879.526

    clipboard.setText(valid)
    app.processEvents()
    assert len(received) == 1
    assert unchanged

    clipboard.setText("-10, 20, 30")
    app.processEvents()
    assert len(received) == 2



def test_copied_skin_code_names_the_species_without_moving_the_player():
    app = QApplication.instance() or QApplication([])
    clipboard = app.clipboard()
    monitor = ClipboardCoordinateMonitor(clipboard)
    species, positions = [], []
    monitor.species_copied.connect(species.append)
    monitor.position_copied.connect(positions.append)
    clipboard.setText("Beipiaosaurus010363636FF352A2AFFA7A697FF51515AFF70707EFFF2BE55FF")
    app.processEvents()
    assert species == ["Beipiaosaurus"] and positions == []
