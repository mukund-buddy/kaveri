# Kaveri 2.0 — Complete Setup & Customization Tutorial

This guide walks through installing, using, customizing, and uninstalling **Kaveri 2.0** on any KDE Plasma 6 Linux desktop.

---

## 1. Prerequisites

Make sure you are running **KDE Plasma 6.x** (`plasmashell --version`) and have **IBM Plex** fonts installed.

### Kubuntu / Ubuntu / Debian
```bash
sudo apt update
sudo apt install -y fonts-ibm-plex python3-pil
```

### Arch Linux / EndeavourOS / Manjaro
```bash
sudo pacman -S --needed ttf-ibm-plex python-pillow
```

### Fedora KDE
```bash
sudo dnf install -y ibm-plex-fonts-all python3-pillow
```

> **Note:** `python3-pil` (Pillow) is only needed if you want to modify `tokens.json` and rebuild `./dist`. The pre-built `./dist` is already included in the repository!

---

## 2. Download & Install (30 seconds)

### Option A: Using Git
```bash
git clone https://github.com/mukund-buddy/kaveri.git
cd kaveri
chmod +x apply.sh uninstall.sh verify.sh
./apply.sh
```

### Option B: Using the Release ZIP / Tarball
```bash
unzip kaveri-github-mukund-buddy.zip
cd kaveri
chmod +x apply.sh uninstall.sh verify.sh
./apply.sh
```

### What `apply.sh` does safely
1. Saves a one-time backup of your existing KDE configs to `~/.config/kaveri/pre-kaveri-backup/`.
2. Copies the Kaveri Plasma theme, Aurorae window decoration, icons, colour scheme, Konsole profile, wallpapers, and 4 custom Home Screen widgets into `~/.local/share/`.
3. Applies GTK 3/4 dark styling and fontconfig (backing up existing files once as `*.pre-kaveri`).
4. Optionally appends a lightweight Kaveri prompt block to `~/.bashrc`.
5. Restarts `plasmashell`, creates 2 workspaces, and configures the **Top Floating Status Bar + Bottom Auto-Dodging Dock + Home Screen Studio Widgets**.

---

## 3. Verifying Your Install

Run the read-only health check:

```bash
./verify.sh
```

All checks should pass (`0 failed`), confirming the colour scheme, Aurorae decoration, fonts, core icons, System Settings `kcm_*` icons, wallpaper, 4 custom plasmoids, and backup snapshot.

---

## 4. Using the Desktop & Home Screen Widgets

- **Top Status Bar (32 px):**
  - **Left:** Kaveri launcher (`Alt+F1` or `Super`) and Workspace switcher (`1 | 2`).
  - **Center:** Centered date & time.
  - **Right:** System tray and Show Desktop toggle.
- **Bottom Floating Dock (46 px):**
  - Centered pill dock with your pinned apps and Trash.
  - Configured in **`dodgewindows`** mode: whenever a window maximizes or approaches the dock, it smoothly hides so you never lose vertical screen space. Move your cursor to the bottom edge to reveal it anytime.
- **Home Screen Widgets:**
  1. **Dawn Clock (`org.kaveri.clock`):**
     - Click `12H` / `24H` to switch time format.
     - Click `Clock | Focus` to open the built-in **Focus Timer** (`5m`, `15m`, `25m`, `45m` presets).
     - Right-click the widget → *Configure* (or edit `greetingName` in Plasma config) if you want a custom greeting name.
  2. **System Vitals (`org.kaveri.vitals`):**
     - Live CPU %, package temperature (`°C`), RAM (`GB`), `/` free disk space, and Battery/AC status.
     - Click `↗` in the top-right corner of the card to open `plasma-systemmonitor`.
  3. **Workspace Hub (`org.kaveri.hub`):**
     - Automatically displays **Now Playing** media controls (album art, track, artist, Prev / Play-Pause / Next) whenever any MPRIS2 player (browser, VLC, Spotify, etc.) is active.
     - Includes one-click tiles for **Terminal**, **Files**, **Browser**, **Notes**, **Settings**, and **Lock**.
  4. **Desk Notes (`org.kaveri.notes`):**
     - Switch between **Tasks** (quick interactive checklist) and **Pad** (free-form scratchpad). Everything persists automatically inside Plasma's widget config.

---

## 5. Customizing Colors, Radii, or Fonts (`tokens.json`)

Everything in Kaveri is generated from [tokens.json](../tokens.json).

1. Open `tokens.json` and tweak `accent_hue`, `neutral_hue`, `ramp` lightness steps, `radii`, or `fonts`.
2. Audit contrast to ensure all UI and terminal text stays crisp and accessible:
   ```bash
   python3 contrast_check.py
   ```
3. Rebuild `./dist` (regenerates SVG icons, Plasma frames, Aurorae decoration, Konsole scheme, GTK CSS, and 2× supersampled wallpapers):
   ```bash
   python3 build.py
   ```
4. Re-apply to your live desktop:
   ```bash
   ./apply.sh
   ```

---

## 6. Troubleshooting & Clean Uninstall

### Shell looks stuck or widgets did not appear
Restart `plasmashell` cleanly:
```bash
systemctl --user restart plasma-plasmashell.service
```

### How to completely uninstall & revert
```bash
./uninstall.sh --yes
```
This restores your pre-Kaveri KDE configs from `~/.config/kaveri/pre-kaveri-backup/`, restores GTK/fontconfig backups, removes the `.bashrc` marker block, deletes Kaveri files from `~/.local/share/`, and restarts `plasmashell`.

### Emergency TTY recovery
If your graphical session ever misbehaves:
1. Press `Ctrl + Alt + F3` and log in.
2. Run `cd /path/to/kaveri && ./uninstall.sh --yes`.
3. Press `Ctrl + Alt + F2` (or reboot).
