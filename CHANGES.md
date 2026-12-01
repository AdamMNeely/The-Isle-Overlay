# Changes from the original

This fork is based on [hartwin-journey/The-Isle-Overlay](https://github.com/hartwin-journey/The-Isle-Overlay) (`main` at `93cfe16`). It adds full Linux support: Automatic Tracking, a Mini Map that stays above the game on Wayland and GNOME, and one-command setup. Windows behaviour is unchanged.

## Summary

| Feature | Original (Linux) | This fork (Linux) |
|---|---|---|
| Automatic OCR tracking | ❌ Windows only | ✅ Tesseract |
| Screen capture on Wayland | ❌ | ✅ grim (wlroots) or xdg-desktop-portal |
| Mini Map above fullscreen game on every workspace | ❌ normal window | ✅ layer-shell overlay (KDE, COSMIC, Sway, Hyprland, niri, river); X11 overlay on GNOME |
| Setup | Manual venv + pip | `sh run.sh` does everything |
| App launcher entry | ❌ | ✅ added automatically |

## Automatic Tracking on Linux

- **OCR engine:** Tesseract is used on Linux and macOS through a small `OcrEngine` interface. Windows keeps its built-in OCR. Images are passed through stdin/stdout and never written to disk. If Tesseract is missing, the app shows the install command for your distro. Set `TESSERACT_CMD` if `tesseract` is not on your `PATH`.
- **Screen capture:** the method is picked automatically. Qt's grab is used on Windows, macOS and X11; on Wayland, `grim` (wlroots) is tried first, then the xdg-desktop-portal Screenshot API (GNOME, KDE).
- **Area picker on Wayland:** shows a frozen snapshot as an overlay, after a countdown (5 s by default) so you can switch to the game's workspace first. Ordinary windows are no longer hidden and re-shown on Wayland, which used to put them behind fullscreen games.

## Tracking reliability (all platforms)

- **Self-recovering:** a watchdog abandons any OCR read that has not returned after 15 s. Before, one lost result stalled tracking until a restart.
- **Capture failures are temporary:** tracking keeps polling and re-detects capture methods instead of switching itself off. A method that has worked once is never dropped.
- **Clipped labels:** if a tight capture box cuts off "Lat"/"Long", values are still read from the panel layout. Only complete game-format numbers (grouped, three decimals) are accepted.
- **Misread rejection:**
  - values split by a dropped decimal point (e.g. `924 486`) are rejected;
  - a jump further than the player could have travelled needs four consistent reads instead of two. Respawns are still accepted after a few seconds.
- **Faster confirmation:** an unreadable frame no longer discards a pending read (kept for up to 4 s), and the confirming read follows after 250 ms.
- **Logging:** status changes, watchdog recoveries and what OCR saw during failure streaks are written to `logs/companion.log`.

## Mini Map overlay on Linux

- **Layer-shell desktops** (KDE Plasma, COSMIC, Sway, Hyprland, niri, river): the Mini Map is a wlr-layer-shell overlay surface (via `pywayland`). It stays above the game on every workspace, including fullscreen, with no window rules. In click-through mode all input goes straight to the game.
  - Edit mode forwards pointer input to the Mini Map. While editing, a transparent click-catcher covers the rest of the monitor, so a game holding the mouse cannot keep the cursor away. Clicking outside the Mini Map leaves edit mode. Keyboard focus is never taken.
  - Dragging is clamped to the monitor and pointer motion is coalesced, so fast mice cannot queue resizes after release.
  - `ISLE_COMPANION_LAYER_SHELL=0` forces a normal window.
- **GNOME Wayland** (no layer-shell): the app runs under XWayland, and the Mini Map and area picker are override-redirect X11 windows, which GNOME draws above fullscreen windows on every workspace. Click-through uses an empty input shape. `ISLE_COMPANION_X11_OVERLAY=0` turns this off.
- **Interaction hotkey:** it is observed without consuming input. It works on X11, and on Wayland while an XWayland window (including The Isle under Proton) has focus. Backslash was added as a bindable key.

## Setup and launching

- **`sh run.sh` is the whole setup.** On first run it:
  - creates `.venv` and installs `requirements.txt`;
  - installs `requirements-wayland.txt` (`pywayland`) only on layer-shell desktops. If that fails, the Mini Map falls back to a normal window instead of breaking the install;
  - installs Tesseract (and `grim` on wlroots) with your package manager via `sudo` or `pkexec`. Supported: Arch/CachyOS/Manjaro/EndeavourOS, Debian/Ubuntu/Mint/Pop!_OS, Fedora/Nobara, openSUSE, Void, Alpine. Image-based systems (Silverblue, Bazzite, SteamOS), NixOS, Gentoo and unknown distros are never modified;
  - reruns setup only when the requirements or the desktop change.
- **Environment detection** (`core/linux_environment.py`): detects distro, session, desktop and installed tools. Everything is logged at startup, and any missing items are listed in the app with exact install commands.
- **App launcher entry:** `run.sh` (via `tools/install_linux_launcher.py`) writes a desktop entry and icon to `~/.local/share`, so the app can be started from the app menu (search "Isle"). It is refreshed if the project folder moves.
- `pywayland` moved out of `requirements.txt` into the optional `requirements-wayland.txt`.

## Environment variables

| Variable | Effect |
|---|---|
| `ISLE_COMPANION_LAYER_SHELL=0` | Don't use the Wayland layer-shell overlay |
| `ISLE_COMPANION_X11_OVERLAY=0` | Don't use the override-redirect overlay on GNOME/XWayland |
| `ISLE_COMPANION_NO_SYSTEM_INSTALL=1` | `run.sh` won't install system packages |
| `ISLE_COMPANION_NO_LAUNCHER=1` | `run.sh` won't create the app launcher entry |
| `ISLE_COMPANION_DEBUG_INPUT=1` | Log overlay pointer events |
| `TESSERACT_CMD` | Full path to `tesseract` |

## Tests and fixes

- New tests cover the tracker, environment detection, launcher, Linux OCR, the Wayland overlay and the X11 overlay.
- The calibration hash test now normalises line endings, so it passes on Linux/macOS checkouts and Ubuntu CI. It used to fail there because the hash was recorded from a CRLF Windows checkout.
- Tests create a full `QApplication`, so they pass in any order.
