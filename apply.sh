#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# apply.sh — install Kaveri into the current user's home and switch to it.
#
# Everything here is user-space; no sudo, no system packages, no SDDM edits.
# Re-running the script is safe: theme directories are replaced atomically
# from ./dist, and existing user configs are parked once as *.pre-kaveri.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SRC="$HERE/dist"
DATA="$HOME/.local/share"
CONF="$HOME/.config"

say()  { printf '  %s\n' "$*"; }
head2() { printf '\n[%s]\n' "$*"; }
die()  { printf '\n  ERROR: %s\n' "$*" >&2; exit 1; }

[ -d "$SRC" ] || die "dist/ missing — run: python3 build.py"

head2 "1/6 assets and safety backup"
install -d "$DATA/plasma/desktoptheme" "$DATA/plasma/look-and-feel" \
           "$DATA/plasma/plasmoids" \
           "$DATA/aurorae/themes" "$DATA/icons" "$DATA/color-schemes" \
           "$DATA/konsole" "$DATA/wallpapers" "$CONF/kaveri/pre-kaveri-backup" \
           "$CONF/fontconfig" "$CONF/gtk-3.0" "$CONF/gtk-4.0"

# Portable one-time backup of KDE configs so uninstall.sh works on any machine
for cfg in kdeglobals plasmarc kwinrc ksplashrc konsolerc dolphinrc kcminputrc \
           plasmashellrc plasma-org.kde.plasma.desktop-appletsrc; do
    if [ -e "$CONF/$cfg" ] && [ ! -e "$CONF/kaveri/pre-kaveri-backup/$cfg" ]; then
        cp -a "$CONF/$cfg" "$CONF/kaveri/pre-kaveri-backup/$cfg"
    fi
done

for pair in \
    "plasma/desktoptheme/kaveri:$DATA/plasma/desktoptheme/kaveri" \
    "plasma/look-and-feel/kaveri:$DATA/plasma/look-and-feel/kaveri" \
    "aurorae/themes/kaveri:$DATA/aurorae/themes/kaveri" \
    "icons/kaveri:$DATA/icons/kaveri" \
    "wallpapers/kaveri:$DATA/wallpapers/kaveri"; do
    s="${pair%%:*}"; d="${pair##*:}"
    rm -rf "$d.tmp"
    cp -a "$SRC/$s" "$d.tmp"
    rm -rf "$d"
    mv "$d.tmp" "$d"
    say "$(basename "$d")"
done

if [ -d "$SRC/plasma/plasmoids" ]; then
    for w in "$SRC/plasma/plasmoids"/*; do
        [ -d "$w" ] || continue
        wn="$(basename "$w")"
        rm -rf "$DATA/plasma/plasmoids/$wn.tmp"
        cp -a "$w" "$DATA/plasma/plasmoids/$wn.tmp"
        rm -rf "$DATA/plasma/plasmoids/$wn"
        mv "$DATA/plasma/plasmoids/$wn.tmp" "$DATA/plasma/plasmoids/$wn"
        say "plasmoid: $wn"
    done
fi

cp -a "$SRC/color-schemes/Kaveri.colors" "$DATA/color-schemes/Kaveri.colors"
cp -a "$SRC/konsole/Kaveri.colorscheme" "$DATA/konsole/Kaveri.colorscheme"
cp -a "$SRC/konsole/Kaveri.profile"     "$DATA/konsole/Kaveri.profile"

# GTK + fontconfig: park the user's previous file once, then install ours.
for pair in \
    "$SRC/gtk-3.0/gtk.css:$CONF/gtk-3.0/gtk.css" \
    "$SRC/gtk-4.0/gtk.css:$CONF/gtk-4.0/gtk.css" \
    "$SRC/gtk-3.0/settings.ini:$CONF/gtk-3.0/settings.ini" \
    "$SRC/gtk-4.0/settings.ini:$CONF/gtk-4.0/settings.ini" \
    "$SRC/fontconfig/fonts.conf:$CONF/fontconfig/fonts.conf"; do
    s="${pair%%:*}"; d="${pair##*:}"
    [ -e "$d" ] && [ ! -e "$d.pre-kaveri" ] && cp -a "$d" "$d.pre-kaveri"
    cp -a "$s" "$d"
done
say "GTK + fontconfig"

cp -a "$SRC/shell/shell.sh" "$CONF/kaveri/shell.sh"
chmod 0644 "$CONF/kaveri/shell.sh"
if ! grep -q "kaveri prompt" "$HOME/.bashrc" 2>/dev/null; then
    {
        printf '\n# >>> kaveri prompt >>>\n'
        printf '[ -f "$HOME/.config/kaveri/shell.sh" ] && . "$HOME/.config/kaveri/shell.sh"\n'
        printf '# <<< kaveri prompt <<<\n'
    } >> "$HOME/.bashrc"
    say "shell prompt block added to .bashrc"
else
    say "shell prompt block already present"
fi

head2 "2/6 caches and fonts"
gtk-update-icon-cache -f -t "$DATA/icons/kaveri" >/dev/null 2>&1 || true
fc-cache -f >/dev/null 2>&1 || true
kbuildsycoca6 >/dev/null 2>&1 || true

head2 "3/6 global theme"
if plasma-apply-lookandfeel --apply kaveri >/dev/null 2>&1; then
    say "applied Look-and-Feel: kaveri"
else
    say "Look-and-Feel helper failed; applying pieces individually"
    plasma-apply-colorscheme Kaveri >/dev/null 2>&1 || true
    plasma-apply-desktoptheme kaveri >/dev/null 2>&1 || true
fi

head2 "4/6 explicit keys"
# The explicit keys are the contract: they do not depend on the L&F helper
# version or on the user having clicked "Apply" in System Settings.
kwriteconfig6 --file kdeglobals --group KDE     --key LookAndFeelPackage kaveri
kwriteconfig6 --file kdeglobals --group KDE     --key widgetStyle Breeze
kwriteconfig6 --file kdeglobals --group KDE     --key AnimationDurationFactor 0.5
kwriteconfig6 --file kdeglobals --group General --key ColorScheme Kaveri
kwriteconfig6 --file kdeglobals --group General --key font "IBM Plex Sans,10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key fixed "IBM Plex Mono,10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key menuFont "IBM Plex Sans,10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key toolBarFont "IBM Plex Sans,10,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group General --key smallestReadableFont "IBM Plex Sans,9,-1,5,400,0,0,0,0,0"
kwriteconfig6 --file kdeglobals --group Icons   --key Theme kaveri
kwriteconfig6 --file plasmarc   --group Theme   --key name kaveri
kwriteconfig6 --file kcminputrc --group Mouse   --key cursorTheme breeze_cursors
kwriteconfig6 --file kcminputrc --group Mouse   --key cursorSize 24
kwriteconfig6 --file ksplashrc  --group KSplash --key Theme kaveri
kwriteconfig6 --file konsolerc  --group "Desktop Entry" --key DefaultProfile Kaveri.profile
kwriteconfig6 --file dolphinrc  --group General        --key ColorScheme Kaveri
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key library org.kde.kwin.aurorae
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key theme __aurorae__svg__kaveri
kwriteconfig6 --file kwinrc --group org.kde.kdecoration2 --key BorderSize None
if [ "$(qdbus6 org.kde.KWin /VirtualDesktopManager org.freedesktop.DBus.Properties.Get org.kde.KWin.VirtualDesktopManager count 2>/dev/null || echo 1)" -lt 2 ]; then
    qdbus6 org.kde.KWin /VirtualDesktopManager org.kde.KWin.VirtualDesktopManager.createDesktop 1 "2" >/dev/null 2>&1 || true
fi
qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
say "colours, icons, fonts, decoration, cursor, Konsole, splash, workspaces"

head2 "5/6 restart shell and apply Kaveri 2.0 layout"
systemctl --user stop plasma-plasmashell.service 2>/dev/null \
    || kquitapp6 plasmashell 2>/dev/null || true
sleep 1
systemctl --user start plasma-plasmashell.service 2>/dev/null || {
    setsid plasmashell >/dev/null 2>&1 &
}
sleep 4

if [ -f "$SRC/layout/kaveri-layout.js" ]; then
    LAYOUT_JS="$(cat "$SRC/layout/kaveri-layout.js")"
    qdbus6 org.kde.plasmashell /PlasmaShell org.kde.PlasmaShell.evaluateScript "$LAYOUT_JS" \
        >/dev/null 2>&1 && say "top bar, floating dock, and home screen widgets applied" \
        || say "layout scripting failed (check plasmashell dbus)"
fi

# Image wallpaper: pick 1920x1080 on FullHD+ screens, 1366x768 otherwise.
WP_IMG="$DATA/wallpapers/kaveri/contents/images/1366x768.jpg"
SCR_W="$(kscreen-doctor -o 2>/dev/null | grep -oE '[0-9]{3,4}x[0-9]{3,4}' | head -n1 | cut -dx -f1 || true)"
if [ -n "$SCR_W" ] && [ "$SCR_W" -ge 1600 ] 2>/dev/null; then
    WP_IMG="$DATA/wallpapers/kaveri/contents/images/1920x1080.jpg"
fi
plasma-apply-wallpaperimage "$WP_IMG" \
    >/dev/null 2>&1 || say "wallpaper helper failed; pick Kaveri in System Settings"

qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
kbuildsycoca6 >/dev/null 2>&1 || true

head2 "done"
say "Kaveri 2.0 applied."
say "Verify:    $HERE/verify.sh"
say "Uninstall: $HERE/uninstall.sh --yes"
