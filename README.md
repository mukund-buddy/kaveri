# Kaveri 2.0

**A calm, bespoke river-stone desktop theme & home-screen workspace for KDE Plasma 6.**

Kaveri replaces the default Linux bottom-taskbar aesthetic with a clean **Top Status Bar + Auto-Dodging Floating Dock + Native Home Screen Dashboard**, built around OKLCH green-grey neutrals, a muted celadon accent, and a signature 1-pixel "waterline" across panels, dialogs, tooltips, and window titlebars.

![Kaveri 2.0 Preview](screenshots/preview.png)

| Dolphin | Kate | System Settings | Wallpaper |
|---|---|---|---|
| ![Dolphin](screenshots/dolphin.png) | ![Kate](screenshots/kate.png) | ![Colors](screenshots/systemsettings-colors.png) | ![Wallpaper](screenshots/wallpaper.png) |

## Quick Install (Tutorial)

> Full beginner-to-customizer walkthrough: **[docs/TUTORIAL.md](docs/TUTORIAL.md)**

### 1. Install font & build dependencies
- **Kubuntu / Ubuntu:** `sudo apt update && sudo apt install -y fonts-ibm-plex python3-pil`
- **Arch Linux:** `sudo pacman -S --needed ttf-ibm-plex python-pillow`
- **Fedora KDE:** `sudo dnf install -y ibm-plex-fonts-all python3-pillow`

### 2. Clone & apply (user-space only, no `sudo`)
```bash
git clone https://github.com/mukund-buddy/kaveri.git
cd kaveri
chmod +x apply.sh uninstall.sh verify.sh
./apply.sh
```

### 3. Verify or revert anytime
```bash
./verify.sh            # read-only check of keys, icons, fonts, and widgets
./uninstall.sh --yes   # restore your pre-Kaveri KDE configuration cleanly
```

## What's included

- **Spatial Layout (Top Bar + Floating Dock)** — [layout/kaveri-layout.js](layout/kaveri-layout.js)
  - **Top Floating Status Bar (32 px):** Kaveri Kickoff mark (`Alt+F1`), 2-workspace pager, centered clock & date, system tray, and show-desktop toggle.
  - **Bottom Centered Floating Dock (46 px):** Shrinks to fit pinned apps and auto-dodges windows (`dodgewindows`) so maximized windows get full screen height.
- **4 Native Home Screen Widgets (QtQuick / Plasma 6 — zero extra background daemons)** — [plasmoids/](plasmoids/)
  - `org.kaveri.clock` — Editorial dawn clock (`12H`/`24H`), time-of-day greeting, Solar Day Progress bar, and built-in **Focus Timer** (`5m`, `15m`, `25m`, `45m`).
  - `org.kaveri.vitals` — Live CPU usage & package temperature (`°C`), RAM (`GB`), `/` free storage, battery/AC status, uptime, and one-click `plasma-systemmonitor` launch.
  - `org.kaveri.hub` — Live MPRIS2 **Now Playing** media controls (album art, track, artist, Prev / Play-Pause / Next) + 6 quick-launch tiles (`Terminal`, `Files`, `Browser`, `Notes`, `Settings`, `Lock`).
  - `org.kaveri.notes` — Persistent **Tasks checklist** and **Scratchpad (`Pad`)** stored in Plasma applet configuration.
- **Window Decorations (Aurorae `__aurorae__svg__kaveri`)** — 32 px titlebar, 1 px celadon waterline, crisp outer rim, and circular pill window controls with soft coral close on hover.
- **Plasma Style & Colour Scheme** — Recoloured Breeze SVG tree with `.Kaveri-Waterline` highlight; WCAG-checked UI and ANSI-16 palettes (`contrast_check.py`).
- **Icons** — 68 signature icon names across 9 sizes (`16–256 px` + scalable) covering folders, Dolphin, Konsole, Kate, System Settings, store, archives, media, and file types, inheriting `breeze-dark,breeze,hicolor`.
- **Apps & Typography** — `Kaveri` Konsole profile & colour scheme, GTK 3/4 CSS & `settings.ini`, `IBM Plex Sans` (UI) + `IBM Plex Mono` (fixed).
- **Generated Wallpaper ("Misty Gorge at Dawn")** — Procedurally rendered 2× supersampled dawn landscape (`1366×768` and `1920×1080` dithered JPEG) plus static KSplash & Look-and-Feel previews.

## Customize from `tokens.json`

`tokens.json` is the single source of truth for palette, radii, and fonts:

```bash
python3 contrast_check.py   # audits all UI + ANSI-16 contrast bands
python3 build.py            # rebuilds ./dist from tokens.json
./apply.sh                  # re-applies changes to your Plasma session
```

## Contributing & Maintenance

This repository is shared as a complete, self-contained Plasma 6 setup and is maintained casually without a fixed update schedule. Community PRs and forks are welcome — please read **[CONTRIBUTING.md](CONTRIBUTING.md)** before submitting changes.

## License & Credits

- Theme artwork, SVG icons, Aurorae decoration, wallpaper, and the Kaveri name: **LGPL-2.1-or-later** ([LICENSES/LGPL-2.1-or-later.txt](LICENSES/LGPL-2.1-or-later.txt)).
- Build, apply, uninstall, verification scripts, layout script, and QML widgets: **MIT** ([LICENSES/MIT.txt](LICENSES/MIT.txt)).
- Structural base: KDE Breeze (**LGPL-2.1-or-later**); IBM Plex fonts (**SIL OFL 1.1**).
- Full details: [LICENSE](LICENSE), [CREDITS.md](CREDITS.md), [DESIGN.md](DESIGN.md).

Author: **mukund-buddy** · 2026
