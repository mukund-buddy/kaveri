# Contributing to Kaveri 2.0

Thank you for your interest in improving **Kaveri 2.0**!

> **Maintenance note:** This project is published as a complete, self-contained KDE Plasma 6 setup and is maintained casually without a fixed release schedule. Clear, self-contained Pull Requests are very welcome — and you are also free to fork and customize it under the [MIT / LGPL-2.1-or-later](LICENSE) licenses.

## Repository layout

- `tokens.json` — Single source of truth for OKLCH palette, radii, spacing, and typography.
- `build.py` — Generates `./dist` (colour scheme, Plasma SVG theme, Aurorae decoration, 68 signature icons, Konsole profile, GTK 3/4 CSS, wallpapers, previews, Look-and-Feel, and packaged plasmoids/layout).
- `contrast_check.py` — Audits all UI and ANSI-16 contrast ratios; exits non-zero on failure.
- `plasmoids/` — 4 native QtQuick / Plasma 6 Home Screen widgets (`org.kaveri.clock`, `org.kaveri.vitals`, `org.kaveri.hub`, `org.kaveri.notes`).
- `layout/kaveri-layout.js` — Plasma scripting layout for the Top Bar, Auto-Dodging Floating Dock, and Home Screen widget grid.
- `apply.sh`, `uninstall.sh`, `verify.sh` — User-space installer, uninstaller, and read-only health check.

## Rules for contributions

1. **Keep it lightweight & daemon-free.** Do not add background processes, autostart services, heavy KWin blur/contrast effects, or large binary assets. Kaveri is designed to run smoothly even on older integrated GPUs (e.g. Intel HD 520) and 1366×768 panels.
2. **Preserve contrast guarantees.** Every palette change must pass `python3 contrast_check.py`.
3. **Edit source, not only `dist/`.** If you change `tokens.json`, `build.py`, `plasmoids/`, or `layout/`, rebuild `./dist` by running `python3 build.py` and include the updated output if applicable.
4. **No personal data.** Never include usernames, hostnames, home directory paths (`/home/<user>`), tokens, or personal screenshots in commits or PRs.
5. **Preserve existing licenses & attribution.** Artwork/Breeze derivatives stay `LGPL-2.1-or-later`; scripts and QML widgets stay `MIT`.

## Pre-PR verification checklist

Before opening a Pull Request, please run:

```bash
python3 contrast_check.py
python3 build.py
bash -n apply.sh uninstall.sh verify.sh
./apply.sh
./verify.sh
```

Verify visually on a real KDE Plasma 6 session (and test `./uninstall.sh --yes` if modifying install/layout scripts).

## Reporting bugs

When opening an issue, please use the bug report template and include:
- Distro & KDE Plasma version (`plasmashell --version`)
- Session type (`echo $XDG_SESSION_TYPE`) & screen resolution
- Full output of `./verify.sh`
