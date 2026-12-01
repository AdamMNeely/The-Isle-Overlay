# Local runtime state

This directory is intentionally free of personal state in source control.

The application creates `settings.json` on first launch and creates
`custom_markers.json` after the first saved waypoint. Both files are ignored by Git because
settings may contain the selected OCR screen rectangle and saved markers may reveal personal
play locations. Deleting either file is safe: settings return to defaults and saved markers
return to an empty list.

`travel_heatmap.json` records how far you have travelled through each 150 m map cell, for
the Travel heat map layer. It is ignored by Git for the same reason. Deleting it, or using
**Clear travel heat map…** in the Layers panel, starts a new history.

`species.json` holds Preferred Food lists the app has learned for dinosaurs that are not in
`data/species.json`. It contains no locations; deleting it only means those lists are
learned again.
