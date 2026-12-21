# Pontis OS · Pulsar

This directory preserves the selected desktop prototype and logo. It does not change the KDE Plasma session or the ISO build.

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
