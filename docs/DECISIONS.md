# Development notes

A few choices in this project are intentional and worth keeping in mind when changing the code.

## Keep the companion separate from the game

Coordinate updates come from either copied text or a user-selected patch of screen pixels for OCR. The app should not read game memory, inject into the renderer, alter files, or send input to The Isle.

## Prefer boring, local state

Settings, calibration, custom markers, and breadcrumbs live locally. There is no account system or telemetry, and normal use should work offline.

## UI copy should sound like a player wrote it

The interface should be clear without sounding overly formal. Short labels are best in toolbars; dialogs can use plain, practical wording that explains what the player should do next.

## Mini Map editing must be hard to trigger accidentally

The overlay should default to click-through during play. Editing mode exists for zooming, panning, resizing, and toggling follow mode, then it should get out of the way again.

## Keep map tuning grouped

The settings dialog intentionally exposes broad controls such as zone intensity and marker opacity instead of every raw layer value. The raw values still exist in settings, but the user-facing controls should stay simple.

## Keep platform code in its own modules

Platform-specific code lives in modules named for the platform (`linux_overlay_interaction.py`, `linux_environment.py`, `linux_launcher.py`, `wayland_layer_overlay.py`, `x11_overlay.py`). Shared modules such as `local_ocr.py` and `screen_capture.py` pick an implementation at runtime, so the rest of the app does not branch on the platform. `core/` does not import from `ui/`; scripts that need both live in `tools/`.

## Linux overlays use desktop protocols, not compositor configuration

On Wayland the Mini Map is a layer-shell overlay surface where the compositor supports it, and an override-redirect XWayland window on GNOME. Both keep it above fullscreen games on every workspace without window rules, extensions or settings the player would have to add. Each can be turned off with an environment variable, which falls back to a normal window.

## Linux setup should not need instructions

`run.sh` sets up the Python environment and installs missing system packages through the distribution's package manager, after asking for the password. It never modifies image-based systems, NixOS, Gentoo or unknown distributions; the app shows the exact command instead. Optional pieces such as `pywayland` stay out of `requirements.txt` so a failed build cannot break the base install.
