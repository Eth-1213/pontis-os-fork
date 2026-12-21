# Pontis OS · Pulsar

This directory preserves the selected desktop prototype and logo. The native Wayland session is maintained separately under config/. See [the handoff](../../REPRISE.md).

Open [Pulsar V7](Pulsar-v7.html) locally in a browser. The standalone prototype includes desktop concept 50, the bottom dock, stacked windows, and the selected launch and return animations. Click a dock icon to launch a simulated app, then press Escape to see it return to the dock.

- [Motion preview](Pulsar-v7.mp4) · [Slow-motion return](Pulsar-v7-icone.mp4)
- Original P1 “Retour” in [black](logo/P1-noir.svg) and [white](logo/P1-blanc.svg), with transparent 1024 × 1024 PNGs in the same directory. The logo is a separate design asset. The prototype retains its original header.

## Rebuild

From this directory, run the following commands with Python 3 to verify the saved HTML against its source.

```sh
python3 src/pulsar.py
cmp Pulsar.html Pulsar-v7.html
```

The generator uses the shared template in src/index.html and the interactive code in src/pulsar.inc. The font and icon licenses are included in src and embedded in the standalone HTML.

## QuickSearch V5

Open [QuickSearch.html](QuickSearch.html) in a browser. The prototype runs offline and needs no KDE libraries. It preserves the V7 desktop and animations, with Apps replacing the launcher in the dock.

- Select QuickSearch in the top bar or press Alt + Space or Ctrl + K when the browser receives those keys.
- Search in a single list. Applications and Fichiers switch to icon grids. The back arrow restores the original query.
- Append `#quicksearch`, `#apps` or `#files` to open a specific view.
- Apps, files and settings use sample data. The prototype does not index the host filesystem or start native programs.

Run `python3 src/quicksearch.py` from this directory to regenerate QuickSearch.html from the V7 archive and src/quicksearch.inc. With Python Playwright and Chromium installed, run `python3 src/test_quicksearch.py` for touch and keyboard checks at two viewport sizes.
