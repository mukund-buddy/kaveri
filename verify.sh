#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# verify.sh — read-only health check for an applied Kaveri theme.
# Prints PASS/FAIL for every surface and exits non-zero if anything is missing.
set -uo pipefail

HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
FAIL=0
PASS=0

ok()   { printf '  [ok ] %s\n' "$*"; PASS=$((PASS + 1)); }
bad()  { printf '  [FAIL] %s\n' "$*"; FAIL=$((FAIL + 1)); }
note() { printf '\n[%s]\n' "$*"; }

key() { # file group key expected
  local got
  got="$(kreadconfig6 --file "$1" --group "$2" --key "$3" 2>/dev/null)"
  if [ "$got" = "$4" ]; then ok "$1/$2/$3 = $got"; else bad "$1/$2/$3 = '$got' (want '$4')"; fi
}

note "build and audit"
[ -d "$HERE/dist" ] && ok "dist/ present" || bad "dist/ missing (run python3 build.py)"
[ -x "$HERE/apply.sh" ] && ok "apply.sh executable" || bad "apply.sh not executable"
if python3 "$HERE/contrast_check.py" >/tmp/kaveri-contrast-check.txt 2>&1; then
  ok "contrast audit (see docs/contrast-audit.txt)"
else
  bad "contrast audit failed (see /tmp/kaveri-contrast-check.txt)"
fi

note "applied keys"
key kdeglobals KDE LookAndFeelPackage kaveri
key kdeglobals General ColorScheme Kaveri
key kdeglobals Icons Theme kaveri
key plasmarc Theme name kaveri
key kwinrc org.kde.kdecoration2 library org.kde.kwin.aurorae
key kwinrc org.kde.kdecoration2 theme __aurorae__svg__kaveri
key ksplashrc KSplash Theme kaveri
key konsolerc "Desktop Entry" DefaultProfile Kaveri.profile

note "installed assets"
for p in \
  "$HOME/.local/share/plasma/desktoptheme/kaveri/metadata.json" \
  "$HOME/.local/share/aurorae/themes/kaveri/decoration.svg" \
  "$HOME/.local/share/aurorae/themes/kaveri/kaverirc" \
  "$HOME/.local/share/icons/kaveri/index.theme" \
  "$HOME/.local/share/color-schemes/Kaveri.colors" \
  "$HOME/.local/share/konsole/Kaveri.colorscheme" \
  "$HOME/.local/share/konsole/Kaveri.profile" \
  "$HOME/.local/share/plasma/look-and-feel/kaveri/metadata.json" \
  "$HOME/.local/share/plasma/plasmoids/org.kaveri.clock/contents/ui/main.qml" \
  "$HOME/.local/share/plasma/plasmoids/org.kaveri.vitals/contents/ui/main.qml" \
  "$HOME/.local/share/plasma/plasmoids/org.kaveri.hub/contents/ui/main.qml" \
  "$HOME/.local/share/plasma/plasmoids/org.kaveri.notes/contents/ui/main.qml" \
  "$HOME/.local/share/wallpapers/kaveri/contents/images/1366x768.jpg" \
  "$HOME/.local/share/wallpapers/kaveri/contents/images/1920x1080.jpg" \
  "$HOME/.config/gtk-3.0/gtk.css" \
  "$HOME/.config/gtk-4.0/gtk.css" \
  "$HOME/.config/fontconfig/fonts.conf" ; do
  [ -e "$p" ] && ok "${p#$HOME/}" || bad "${p#$HOME/} missing"
done

note "fonts"
for family in "IBM Plex Sans" "IBM Plex Mono"; do
  got="$(fc-match "$family" 2>/dev/null | head -1)"
  case "$got" in
    *"$family"*) ok "$family -> $got" ;;
    *) bad "$family -> $got" ;;
  esac
done

note "core icons"
for name in start-here-kaveri org.kde.dolphin utilities-terminal accessories-text-editor \
            preferences-system system-software-update folder inode-directory \
            text-markdown video-mp4 audio-mpeg application-zip; do
  if path="$(kiconfinder6 "$name" 2>/dev/null)" && [ -n "$path" ]; then
    case "$path" in
      *"/kaveri/"*) ok "$name -> ${path#$HOME/}" ;;
      *) bad "$name -> $path (not Kaveri)" ;;
    esac
  else
    bad "$name -> missing"
  fi
done

note "System Settings icon audit"
missing=0
total=0
while IFS= read -r name; do
  [ -z "$name" ] && continue
  total=$((total + 1))
  kiconfinder6 "$name" >/dev/null 2>&1 || { missing=$((missing + 1)); printf '    missing: %s\n' "$name"; }
done < <(grep -h '^Icon=' /usr/share/applications/kcm_*.desktop 2>/dev/null | cut -d= -f2- | sort -u)
[ "$missing" -eq 0 ] && ok "$total kcm icons resolved" || bad "$missing of $total kcm icons missing"

note "wallpaper weight"
for f in "$HOME/.local/share/wallpapers/kaveri/contents/images/1366x768.jpg" \
         "$HOME/.local/share/wallpapers/kaveri/contents/images/1920x1080.jpg"; do
  [ -f "$f" ] || continue
  kb=$(( $(stat -c%s "$f") / 1024 ))
  if [ "$kb" -lt 400 ]; then ok "$(basename "$f") ${kb} KB (<400 KB)"; else bad "$(basename "$f") ${kb} KB (>=400 KB)"; fi
done

note "portable uninstall and backup"
[ -x "$HERE/uninstall.sh" ] && ok "uninstall.sh executable" || bad "uninstall.sh missing"
if [ -d "$HOME/.config/kaveri/pre-kaveri-backup" ]; then
  ok "pre-kaveri-backup present"
elif [ -x "$HOME/desktop-backup/rollback.sh" ]; then
  ok "manual rollback available"
else
  bad "no pre-kaveri backup found (run ./apply.sh first)"
fi

printf '\n%d passed, %d failed\n' "$PASS" "$FAIL"
[ "$FAIL" -eq 0 ]
