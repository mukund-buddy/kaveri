#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# uninstall.sh — cleanly remove Kaveri 2.0 and restore pre-Kaveri user configs.
set -euo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="$HOME/.local/share"
CONF="$HOME/.config"
BACKUP="$CONF/kaveri/pre-kaveri-backup"

if [ "${1:-}" != "--yes" ]; then
    printf 'This will remove Kaveri 2.0 and restore your previous KDE configs.\n'
    printf 'Run with --yes to proceed: %s --yes\n' "$0"
    exit 1
fi

printf '[1/4] restoring backed up configs\n'
if [ -d "$BACKUP" ]; then
    for f in "$BACKUP"/*; do
        [ -e "$f" ] || continue
        cp -a "$f" "$CONF/$(basename "$f")"
    done
else
    plasma-apply-lookandfeel --apply org.kde.breezedark.desktop >/dev/null 2>&1 || true
fi

for f in \
    "$CONF/gtk-3.0/gtk.css" \
    "$CONF/gtk-4.0/gtk.css" \
    "$CONF/gtk-3.0/settings.ini" \
    "$CONF/gtk-4.0/settings.ini" \
    "$CONF/fontconfig/fonts.conf"; do
    if [ -e "$f.pre-kaveri" ]; then
        mv "$f.pre-kaveri" "$f"
    else
        rm -f "$f"
    fi
done

if [ -f "$HOME/.bashrc" ] && grep -q "kaveri prompt" "$HOME/.bashrc"; then
    python3 -c '
import pathlib, re
p = pathlib.Path.home() / ".bashrc"
txt = p.read_text(encoding="utf-8")
txt = re.sub(r"\n?# >>> kaveri prompt >>>.*?# <<< kaveri prompt <<<\n?", "\n", txt, flags=re.S)
p.write_text(txt, encoding="utf-8")
'
fi

printf '[2/4] removing Kaveri assets\n'
rm -rf \
    "$DATA/plasma/desktoptheme/kaveri" \
    "$DATA/plasma/look-and-feel/kaveri" \
    "$DATA/plasma/plasmoids/org.kaveri.clock" \
    "$DATA/plasma/plasmoids/org.kaveri.vitals" \
    "$DATA/plasma/plasmoids/org.kaveri.hub" \
    "$DATA/plasma/plasmoids/org.kaveri.notes" \
    "$DATA/aurorae/themes/kaveri" \
    "$DATA/icons/kaveri" \
    "$DATA/wallpapers/kaveri" \
    "$DATA/color-schemes/Kaveri.colors" \
    "$DATA/konsole/Kaveri.colorscheme" \
    "$DATA/konsole/Kaveri.profile"

printf '[3/4] refreshing caches\n'
fc-cache -f >/dev/null 2>&1 || true
kbuildsycoca6 >/dev/null 2>&1 || true

printf '[4/4] restarting Plasma shell\n'
qdbus6 org.kde.KWin /KWin reconfigure >/dev/null 2>&1 || true
systemctl --user restart plasma-plasmashell.service 2>/dev/null || {
    kquitapp6 plasmashell 2>/dev/null || true
    sleep 1
    setsid plasmashell >/dev/null 2>&1 &
}

printf 'Kaveri removed and previous configuration restored.\n'
