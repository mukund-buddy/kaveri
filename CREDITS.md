# Credits and third-party notices

Kaveri is a derivative theme. The structure and a large part of the visual
vocabulary come from KDE's Breeze; the palette, the waterline motif, the signature
icons and the generated wallpaper are original.

## KDE Breeze

- **Breeze Plasma style** — structural base for the panel, dialogs, tooltips,
  line edits, frames, sliders and other widget SVGs.
  `~/.local/share/plasma/desktoptheme/kaveri/` is a recoloured fork of
  `/usr/share/plasma/desktoptheme/default/`.
- **Breeze Dark colour scheme** — structural template for the `.colors` groups.
  `/usr/share/color-schemes/BreezeDark.colors`.
- **Breeze icons** — fallback icon chain (`breeze-dark`, `breeze`, `hicolor`) and
  the shapes used as reference for the Kaveri file-type icons.
- **Breeze cursors** — reused unchanged (`breeze_cursors`, 24 px).

Breeze is developed by the KDE community and is licensed under the
**GNU Lesser General Public License, version 2.1 or later**
(`LGPL-2.1-or-later`). Copyright belongs to the KDE contributors; see the
`/usr/share/doc/` packages and the KDE repository for the full list.

## Aurorae

The window decoration SVG uses the same 9-slice IDs and metrics as the stock
Breeze/Aurorae decorations. Aurorae is part of KWin/KDE, **LGPL-2.1-or-later**.

## IBM Plex

- **IBM Plex Sans** and **IBM Plex Mono** — UI and fixed-width fonts.
- Copyright © 2017 IBM Corp.
- Licensed under the **SIL Open Font License, version 1.1**
  (`OFL-1.1`). The fonts are installed as system packages (`fonts-ibm-plex`) and are
  not redistributed inside this theme.

## Build tooling

- **Python 3 standard library** — build, colour math, packaging.
- **Pillow (PIL)** — wallpaper, preview and splash raster generation.
  Pillow is licensed under the **HPND** license. It is a build-time dependency and
  is not redistributed here.
- **KDE Plasma 6 / KWin 6 / Aurorae / `plasma-apply-*`** — runtime and install
  tooling, LGPL-2.1-or-later / GPL-2.0-or-later as per each component.

## Original work

- Theme concept, palette, `tokens.json`, `build.py`, `apply.sh`, `verify.sh`,
  `contrast_check.py`.
- The signature icon set, the Kaveri waterline, the Aurorae decoration artwork, the
  generated "river at dawn" wallpaper, the Look-and-Feel package, splash and
  previews.
- Copyright © 2026 **mukund-buddy**.
- Artwork: **LGPL-2.1-or-later**. Build/apply/verification scripts: **MIT**.

## No other assets

No third-party icon packs, cursor packs, photographs, fonts or sound files are
bundled. The wallpaper is drawn procedurally from the palette; the screenshots show
only the theme's own files and a fastfetch system summary.
