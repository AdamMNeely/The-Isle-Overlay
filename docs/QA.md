# Release QA checklist

Automated tests use offscreen Qt. Before a release, run these checks on real Windows and Linux desktops; passing unit tests alone does not establish that the app is bug-free.

## Everyday flows

- Launch with a fresh config; fit, pan, zoom, and copy a game location.
- Place a waypoint, move the player, save a marker, and clear the waypoint.
- Use Find Nearest for water, sanctuary and salt lick from a few places, including inside a sanctuary and near the volcano caves; check the waypoint lands where you would go in game.
- Walk a route several times and another once, then respawn: the heat map shows the first in red, the second faintly, and no line for the respawn. Restart and check it is still there; clear it and check it stays cleared.
- Click Skin Code on the Tab screen: the status bar names the dinosaur and Find Nearest lists its preferred foods. With dinosaur detection set up, switch to another known dinosaur and check it is picked up from the food list; for an unknown one, check it asks for the skin code and then learns its foods.
- Leave the position unread for over 30 seconds: both maps fade the marker and show its age; opening Tab again (even without moving) clears it.
- Toggle layers and breadcrumbs from the panel and shortcuts; confirm both maps and checkboxes agree.
- Hide/show the Full Map and restart; confirm the Layers preference is preserved.
- Check toolbar overflow and navigation text at 820 × 560 and at 125%, 150%, and 200% display scaling.
- Navigate settings and toolbar controls with the keyboard; check visible focus and menu contrast.

## Native desktop integration

- Edit the Mini Map from the toolbar, then press the configured shortcut: the next press should return it to click-through mode.
- Check square/circle layouts, resizing, opacity, player follow, and click-through over a borderless game window.
- Check tray actions and shutdown with and without an available system tray.
- Configure OCR, cancel setup, change capture area, enable/disable tracking, and verify source/status text and clipboard fallback. On Linux, check Tesseract with each capture method: Qt grab (X11), `grim` (wlroots) and the desktop portal (GNOME, KDE).
- On Linux, verify the edit shortcut on X11/XWayland (including in-game under Proton) and the toolbar fallback on native Wayland.
- On a layer-shell desktop (KDE Plasma or a wlroots compositor) and on GNOME Wayland, check the Mini Map stays above a fullscreen game on every workspace, stays click-through, and that edit mode, dragging and leaving edit mode by clicking outside all work.
- On Linux, run `sh run.sh` on a fresh clone: setup installs what is missing once, later starts skip it, and the app launcher entry appears.
- Move windows between monitors with different scaling; disconnect the secondary monitor and check recovery.

## Local files

- Run tests with `python -m pytest -q`.
- Confirm saved settings and custom markers survive a restart.
- Check behavior when config/data folders are read-only or files are malformed. Type recovery is tested, but write failures still need native/manual review.
- Build with `tools/build_exe.py` and launch the packaged app on a clean machine.

Keep game integration external: clipboard and user-selected screen pixels only. No process inspection, injected overlays, or game input automation.
