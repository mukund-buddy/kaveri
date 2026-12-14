#!/usr/bin/env python3
# SPDX-License-Identifier: MIT
"""
build.py — Kaveri theme generator.

Single source of truth: tokens.json. Generates a complete, self-contained
KDE Plasma 6 theme set into ./dist:

  color scheme, Plasma desktop theme (Breeze structural base + Kaveri art),
  Aurorae window decoration, icon theme, Konsole scheme/profile,
  GTK3/GTK4 palette, wallpaper package, Look-and-Feel package with splash.

Everything is derived from the palette; the build fails if any contrast band
from the calm-design contract is violated.

Run:  python3 build.py            # build ./dist
      python3 build.py --check    # contrast audit only
"""
from __future__ import annotations

import argparse
import json
import math
import os
import shutil
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
DIST = os.path.join(HERE, "dist")
STOCK_THEME = "/usr/share/plasma/desktoptheme/default"
STOCK_SCHEME = "/usr/share/color-schemes/BreezeDark.colors"
STOCK_LOOKANDFEEL = "/usr/share/plasma/look-and-feel/org.kde.breeze.desktop"

# ---------------------------------------------------------------- colour math


def oklch_to_linear(L: float, C: float, H: float):
    h = math.radians(H)
    a, b = C * math.cos(h), C * math.sin(h)
    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b
    l, m, s = l_ ** 3, m_ ** 3, s_ ** 3
    return (
        4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s,
        -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s,
        -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s,
    )


def gamma(x: float) -> float:
    return 12.92 * x if x <= 0.0031308 else 1.055 * (x ** (1 / 2.4)) - 0.055


def oklch(L_pct: float, C: float, H: float) -> str:
    L = L_pct / 100.0
    for _ in range(80):  # reduce chroma until the colour fits sRGB
        r, g, b = oklch_to_linear(L, C, H)
        if all(-0.0005 <= v <= 1.0005 for v in (r, g, b)):
            break
        C *= 0.94
    rgb = [max(0.0, min(1.0, gamma(v))) for v in (r, g, b)]
    return "#%02x%02x%02x" % tuple(round(v * 255) for v in rgb)


def hex_rgb(h: str):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


def rgb_csv(h: str) -> str:
    h = h.lstrip("#")
    return ",".join(str(int(h[i:i + 2], 16)) for i in (0, 2, 4))


def blend(fg: str, bg: str, alpha: float) -> str:
    f, b = hex_rgb(fg), hex_rgb(bg)
    return "#%02x%02x%02x" % tuple(
        round((f[i] * alpha + b[i] * (1 - alpha)) * 255) for i in range(3)
    )


def luminance(h: str) -> float:
    def lin(c: float) -> float:
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4

    r, g, b = (lin(c) for c in hex_rgb(h))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contrast(a: str, b: str) -> float:
    la, lb = luminance(a), luminance(b)
    hi, lo = max(la, lb), min(la, lb)
    return (hi + 0.05) / (lo + 0.05)


# ---------------------------------------------------------------- palette

def palette(t: dict) -> dict:
    nh, nc = t["neutral_hue"], t["neutral_chroma"]
    p = {k: oklch(v, nc, nh) for k, v in t["ramp"].items()}
    ah, ac = t["accent_hue"], t["accent_chroma"]
    for k, v in t["accent_steps"].items():
        p[k if k != "base" else "base"] = oklch(v, ac, ah)
    # keep the requested accent names predictable
    p["base"] = oklch(t["accent_steps"]["base"], ac, ah)
    p["hi"] = oklch(t["accent_steps"]["hi"], ac * 0.72, ah)
    for k, v in t["semantic"].items():
        p[k] = oklch(v["L"], v["C"], v["H"])
    p["on_accent"] = oklch(16, 0.010, nh)
    p["shadow"] = oklch(8, 0.006, nh)
    p["selection"] = blend(p["base"], p["surface"], 0.30)
    p["hover"] = blend(p["base"], p["surface2"], 0.15)
    # icon-only tones (not part of the UI palette budget)
    p["fold"] = blend(p["base"], p["surface2"], 0.42)
    p["paper"] = blend(p["text"], p["surface2"], 0.22)
    p["stone"] = p["border_hi"]
    return p


CHECKS = [
    # label, fg, bg, minimum, maximum
    ("body text on bg", "text", "bg", 7.0, 11.0),
    ("body text on surface", "text", "surface", 7.0, 11.0),
    ("body text on surface2", "text", "surface2", 7.0, 11.0),
    ("body text on surface3", "text", "surface3", 7.0, 11.0),
    ("secondary on surface", "secondary", "surface", 4.5, 10.0),
    ("secondary on bg", "secondary", "bg", 4.5, 10.0),
    ("disabled on surface", "disabled", "surface", 3.0, 6.0),
    ("focus ring on bg", "hi", "bg", 3.0, 12.0),
    ("accent link on surface", "base", "surface", 4.0, 9.0),
    ("on-accent text", "on_accent", "base", 4.5, 15.0),
    ("error on surface", "error", "surface", 3.0, 10.0),
    ("warn on surface", "warn", "surface", 4.0, 12.0),
    ("ok on surface", "ok", "surface", 3.0, 10.0),
    ("info on surface", "info", "surface", 4.0, 11.0),
    ("selection text", "bright", "selection", 4.5, 14.0),
]


def check(p: dict, ansi: dict | None = None) -> list[str]:
    fails: list[str] = []
    for label, fg, bg, lo, hi in CHECKS:
        c = contrast(p[fg], p[bg])
        ok = lo <= c <= hi
        print(f"  [{'ok ' if ok else 'FAIL'}] {label:26s} {c:5.2f}:1  (need {lo}-{hi})")
        if not ok:
            fails.append(f"{label}: {c:.2f}:1")
    if ansi:
        for i, c in ansi.items():
            cr = contrast(c, p["bg"])
            ok = cr >= 4.5
            print(f"  [{'ok ' if ok else 'FAIL'}] ansi {i:>2} {c}        {cr:5.2f}:1  (need >=4.5)")
            if not ok:
                fails.append(f"ansi {i}: {cr:.2f}:1")
    return fails


# ---------------------------------------------------------------- file helpers

def write(rel: str, text: str, root: str = DIST) -> None:
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)


def svg(rel: str, body: str, w: int, h: int, crisp: bool = False) -> None:
    rendering = "crispEdges" if crisp else "geometricPrecision"
    write(
        rel,
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
        f'viewBox="0 0 {w} {h}" shape-rendering="{rendering}">\n{body}\n</svg>\n',
    )


def rect(x, y, w, h, fill, extra="") -> str:
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{extra}/>'


# ---------------------------------------------------------------- colour scheme

SECTION_MAP = {
    "Colors:Window": ("surface", "bg"),
    "Colors:View": ("surface", "bg"),
    "Colors:Button": ("surface2", "surface"),
    "Colors:Selection": ("selection", "surface"),
    "Colors:Tooltip": ("surface3", "surface2"),
    "Colors:Complementary": ("surface2", "bg"),
    "Colors:Header": ("surface2", "surface"),
    "Colors:Header][Inactive": ("surface", "bg"),
}


def build_colors(p: dict, t: dict) -> None:
    out: list[str] = []
    section = ""
    for line in open(STOCK_SCHEME, encoding="utf-8").read().splitlines():
        if line.startswith("["):
            section = line.strip("[]")
            out.append(line)
            continue
        if "=" not in line or line.startswith("#"):
            out.append(line)
            continue
        key, _val = line.split("=", 1)

        if section == "General":
            if key == "ColorScheme":
                out.append("ColorScheme=Kaveri")
            elif key == "Name":
                out.append("Name=Kaveri")
            elif key.startswith("Name["):
                continue  # drop Breeze translations
            else:
                out.append(line)
            continue
        if section == "KDE":
            out.append("contrast=4" if key == "contrast" else line)
            continue

        if section == "WM":
            wm = {
                "activeBackground": p["surface2"],
                "activeForeground": p["text"],
                "activeBlend": p["surface3"],
                "inactiveBackground": p["surface"],
                "inactiveForeground": p["disabled"],
                "inactiveBlend": p["secondary"],
            }
            out.append(f"{key}={rgb_csv(wm[key])}" if key in wm else line)
            continue

        if section not in SECTION_MAP:
            out.append(line)
            continue

        base_bg = p[SECTION_MAP[section][0]]
        mapping = {
            "BackgroundNormal": base_bg,
            "BackgroundAlternate": p["surface3"] if base_bg != p["surface3"] else p["surface2"],
            "ForegroundNormal": p["text"],
            "ForegroundInactive": p["secondary"],
            "ForegroundActive": p["base"],
            "ForegroundLink": p["base"],
            "ForegroundVisited": p["info"],
            "ForegroundNegative": p["error"],
            "ForegroundNeutral": p["warn"],
            "ForegroundPositive": p["ok"],
            "DecorationFocus": p["base"],
            "DecorationHover": p["hi"],
            "Selection": p["selection"],
        }
        if section == "Colors:Selection":
            mapping.update({
                "BackgroundNormal": p["selection"],
                "BackgroundAlternate": p["surface3"],
                "ForegroundNormal": p["bright"],
                "ForegroundInactive": p["secondary"],
                "DecorationFocus": p["hi"],
            })
        if section == "Colors:Header][Inactive":
            mapping["ForegroundNormal"] = p["secondary"]
        out.append(f"{key}={rgb_csv(mapping[key])}" if key in mapping else line)

    write(f"color-schemes/{t['name']}.colors", "\n".join(out) + "\n")


# ---------------------------------------------------------------- plasma theme

def plasma_copy() -> str:
    name = "kaveri"
    dst = os.path.join(DIST, "plasma", "desktoptheme", name)
    if os.path.isdir(dst):
        shutil.rmtree(dst)
    shutil.copytree(STOCK_THEME, dst)
    return dst


def build_plasma(p: dict, t: dict) -> None:
    """Fork the stock Breeze SVG tree and recolour only its 1 px highlight.

    The Breeze backgrounds are 9-slice frames with masks, margins and
    colour-scheme-aware fills.  Hand-writing that geometry is a losing game,
    so we keep the proven structure (LGPL, credited) and repaint the thin
    top highlight with the Kaveri waterline accent.  Everything else follows
    the Kaveri colour scheme automatically through `currentColor`.
    """
    import gzip
    import re

    name = t["id"]
    dst = plasma_copy()
    meta = {
        "KPlugin": {
            "Authors": [{"Name": "mukund-buddy", "Email": ""}],
            "Category": "Plasma Theme",
            "Description": "Kaveri — calm river-stone Plasma theme: flat surfaces, one-pixel "
                           "waterline, hairline borders, muted celadon accent.",
            "EnabledByDefault": True,
            "Id": name,
            "License": "LGPL-2.1-or-later",
            "Name": t["name"],
            "Version": "1.0.0",
        },
        "X-Plasma-API": "5.0",
    }
    write("plasma/desktoptheme/kaveri/metadata.json", json.dumps(meta, indent=4) + "\n")

    waterline_rule = (
        f".Kaveri-Waterline {{ color:{p['hi']}; stop-color:{p['hi']}; }}\n"
    )
    targets = [
        "widgets/panel-background.svgz",
        "dialogs/background.svgz",
        "widgets/tooltip.svgz",
        "solid/widgets/panel-background.svgz",
        "solid/dialogs/background.svgz",
        "solid/widgets/tooltip.svgz",
        "opaque/widgets/panel-background.svgz",
        "opaque/dialogs/background.svgz",
        "opaque/widgets/tooltip.svgz",
        "translucent/widgets/panel-background.svgz",
        "translucent/dialogs/background.svgz",
        "translucent/widgets/tooltip.svgz",
    ]
    for rel in targets:
        path = os.path.join(dst, rel)
        if not os.path.exists(path):
            continue
        text = gzip.decompress(open(path, "rb").read()).decode("utf-8")
        text = re.sub(r"</style>", waterline_rule + "</style>", text, count=1)

        # Repaint the 1 px top-highlight subpath that Breeze uses inside the
        # "top" frame element. It is the path whose `d` starts at 0,0 and is
        # exactly one unit tall.
        def repaint(match: re.Match) -> str:
            tag = match.group(0)
            if 'class="ColorScheme-Background"' in tag and (
                "V 1 H" in tag or "v -1" in tag
            ):
                tag = tag.replace('class="ColorScheme-Background"',
                                  'class="Kaveri-Waterline"')
                tag = tag.replace('style="opacity:0.5;',
                                  'style="opacity:0.62;', 1)
            return tag

        text = re.sub(r"<path\b[^>]*>", repaint, text)
        with gzip.open(path, "wb", compresslevel=9) as fh:
            fh.write(text.encode("utf-8"))


# ---------------------------------------------------------------- aurorae

def build_aurorae(p: dict, t: dict) -> None:
    name = t["id"]
    bg2, title = p["bg"], p["surface2"]
    line, border_hi, water = p["border"], p["border_hi"], p["hi"]
    txt, txt2 = p["text"], p["disabled"]
    accent = p["base"]

    def r(x, y, w, h, fill, extra=""):
        return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{fill}"{extra}/>'

    # 32 px top frame (1px rim, 1px waterline, 28px titlebar, 1px divider, 1px margin)
    def frame(ox, oy, tb, edge, wl, bold, rim):
        s = [r(ox, oy, 32, 1, rim)]
        s.append(r(ox, oy + 1, 32, 1, wl, f' opacity="{0.95 if bold else 0.30}"'))
        s.append(r(ox, oy + 2, 32, 28, tb))
        s.append(r(ox, oy + 30, 32, 1, edge))
        s.append(r(ox, oy + 31, 32, 1, tb))
        return s

    def corner(ox, oy, left, active):
        rim = border_hi if active else line
        tb = title if active else p["surface"]
        s = [r(ox, oy, 4, 32, bg2)]
        if left:
            s.append(r(ox + 1, oy + 1, 3, 31, rim))
            s.append(r(ox + 2, oy + 2, 2, 29, tb))
        else:
            s.append(r(ox, oy + 1, 3, 31, rim))
            s.append(r(ox, oy + 2, 2, 29, tb))
        return s

    top = [
        '<g id="decoration-topleft">' + "".join(corner(0, 0, True, True)) + "</g>",
        '<g id="decoration-top">' + "".join(frame(4, 0, title, line, water, True, border_hi)) + "</g>",
        '<g id="decoration-topright">' + "".join(corner(36, 0, False, True)) + "</g>",
        '<g id="decoration-left">' + "".join([r(0, 32, 1, 32, bg2), r(1, 32, 1, 32, border_hi), r(2, 32, 2, 32, p["surface"])]) + "</g>",
        f'<rect id="decoration-center" x="4" y="32" width="32" height="32" fill="{p["surface"]}"/>',
        '<g id="decoration-right">' + "".join([r(36, 32, 2, 32, p["surface"]), r(38, 32, 1, 32, border_hi), r(39, 32, 1, 32, bg2)]) + "</g>",
        '<g id="decoration-bottomleft">' + "".join([r(0, 64, 4, 4, bg2), r(1, 64, 3, 2, border_hi)]) + "</g>",
        '<g id="decoration-bottom">' + "".join([r(4, 64, 32, 1, p["surface"]), r(4, 65, 32, 1, border_hi), r(4, 66, 32, 2, bg2)]) + "</g>",
        '<g id="decoration-bottomright">' + "".join([r(36, 64, 4, 4, bg2), r(36, 64, 3, 2, border_hi)]) + "</g>",
    ]
    inactive = [
        '<g id="decoration-inactive-topleft">' + "".join(corner(48, 0, True, False)) + "</g>",
        '<g id="decoration-inactive-top">' + "".join(frame(52, 0, p["surface"], bg2, water, False, line)) + "</g>",
        '<g id="decoration-inactive-topright">' + "".join(corner(84, 0, False, False)) + "</g>",
        '<g id="decoration-inactive-left">' + "".join([r(48, 32, 1, 32, bg2), r(49, 32, 1, 32, line), r(50, 32, 2, 32, p["surface"])]) + "</g>",
        f'<rect id="decoration-inactive-center" x="52" y="32" width="32" height="32" fill="{p["surface"]}"/>',
        '<g id="decoration-inactive-right">' + "".join([r(84, 32, 2, 32, p["surface"]), r(86, 32, 1, 32, line), r(87, 32, 1, 32, bg2)]) + "</g>",
        '<g id="decoration-inactive-bottomleft">' + "".join([r(48, 64, 4, 4, bg2), r(49, 64, 3, 2, line)]) + "</g>",
        '<g id="decoration-inactive-bottom">' + "".join([r(52, 64, 32, 1, p["surface"]), r(52, 65, 32, 1, line), r(52, 66, 32, 2, bg2)]) + "</g>",
        '<g id="decoration-inactive-bottomright">' + "".join([r(84, 64, 4, 4, bg2), r(84, 64, 3, 2, line)]) + "</g>",
    ]
    maximized = [
        '<g id="decoration-maximized-center">' + "".join([
            r(0, 74, 32, 1, bg2), r(0, 75, 32, 1, water),
            r(0, 76, 32, 27, title), r(0, 103, 32, 1, line),
        ]) + "</g>",
        '<g id="decoration-maximized-inactive-center">' + "".join([
            r(48, 74, 32, 1, bg2), r(48, 75, 32, 1, water, ' opacity="0.30"'),
            r(48, 76, 32, 27, p["surface"]), r(48, 103, 32, 1, line),
        ]) + "</g>",
    ]
    masks = []
    for nm, x, y, w, h in [
        ("topleft", 96, 0, 4, 32), ("top", 100, 0, 32, 32), ("topright", 132, 0, 4, 32),
        ("left", 96, 32, 4, 32), ("center", 100, 32, 32, 32), ("right", 132, 32, 4, 32),
        ("bottomleft", 96, 64, 4, 4), ("bottom", 100, 64, 32, 4), ("bottomright", 132, 64, 4, 4),
    ]:
        masks.append(f'<rect id="mask-{nm}" x="{x}" y="{y}" width="{w}" height="{h}" fill="#000000"/>')
    svg("aurorae/themes/kaveri/decoration.svg", "\n".join(top + inactive + maximized + masks), 144, 110, crisp=True)

    def button(kind: str) -> None:
        names = ["active", "hover", "pressed", "inactive", "hover-inactive", "pressed-inactive"]
        cells = []
        for i, x in enumerate(range(0, 144, 24)):
            active = i < 3
            cx, cy = x + 11, 11
            ring_fill = p["surface3"] if active else p["surface2"]
            ring_stroke = line if active else bg2
            glyph = txt if active else txt2
            if i == 1:  # hover
                if kind == "close":
                    ring_fill, ring_stroke, glyph = p["error"], p["error"], p["bright"]
                else:
                    ring_fill, ring_stroke, glyph = p["selection"], accent, p["bright"]
            elif i == 2:  # pressed
                if kind == "close":
                    ring_fill, ring_stroke, glyph = blend(p["error"], bg2, 0.25), p["error"], p["bright"]
                else:
                    ring_fill, ring_stroke, glyph = accent, water, p["bright"]
            elif i == 4:
                if kind == "close":
                    ring_fill, ring_stroke, glyph = blend(p["error"], bg2, 0.15), p["error"], p["bright"]
                else:
                    ring_fill, ring_stroke, glyph = p["surface3"], border_hi, p["bright"]
            elif i == 5:
                if kind == "close":
                    ring_fill, ring_stroke, glyph = blend(p["error"], bg2, 0.28), p["error"], p["bright"]
                else:
                    ring_fill, ring_stroke, glyph = p["border"], border_hi, p["bright"]

            body = [
                f'<rect x="{x}" y="0" width="22" height="22" fill="none"/>',
                f'<circle cx="{cx}" cy="{cy}" r="8.5" fill="{ring_fill}" stroke="{ring_stroke}" stroke-width="1"/>',
            ]
            if kind == "close":
                body.append(
                    f'<path d="M {cx-3.2} {cy-3.2} L {cx+3.2} {cy+3.2} M {cx+3.2} {cy-3.2} L {cx-3.2} {cy+3.2}" '
                    f'stroke="{glyph}" stroke-width="1.5" stroke-linecap="round" fill="none"/>'
                )
            elif kind == "minimize":
                body.append(
                    f'<line x1="{cx-3.5}" y1="{cy+0.5}" x2="{cx+3.5}" y2="{cy+0.5}" '
                    f'stroke="{glyph}" stroke-width="1.5" stroke-linecap="round"/>'
                )
            elif kind == "maximize":
                body.append(
                    f'<rect x="{cx-3.5}" y="{cy-3.5}" width="7" height="7" rx="1.5" '
                    f'stroke="{glyph}" stroke-width="1.4" fill="none"/>'
                )
            else:  # restore
                body.append(
                    f'<rect x="{cx-4}" y="{cy-1.5}" width="5.5" height="5.5" rx="1" '
                    f'stroke="{glyph}" stroke-width="1.3" fill="none"/>'
                )
                body.append(
                    f'<path d="M {cx-1.5} {cy-3.5} H {cx+3.5} V {cy+1.5}" '
                    f'stroke="{glyph}" stroke-width="1.3" stroke-linecap="round" stroke-linejoin="round" fill="none"/>'
                )
            cells.append(f'<g id="{names[i]}-center">' + "".join(body) + "</g>")
        svg(f"aurorae/themes/kaveri/{kind}.svg", "\n".join(cells), 142, 22, crisp=False)

    for k in ("close", "minimize", "maximize", "restore"):
        button(k)

    rc = f"""[General]
ActiveTextColor={rgb_csv(p['text'])}
InactiveTextColor={rgb_csv(p['disabled'])}
TitleAlignment=left
TitleVerticalAlignment=center
Animation=0
ButtonGroupHover=true

[Layout]
BorderTop=32
BorderBottom=4
BorderLeft=4
BorderRight=4
BorderTopMaximized=30
BorderBottomMaximized=0
BorderLeftMaximized=0
BorderRightMaximized=0
TitleEdgeTop=3
TitleEdgeBottom=3
TitleEdgeLeft=12
TitleEdgeRight=8
TitleEdgeTopMaximized=2
TitleEdgeBottomMaximized=2
TitleEdgeLeftMaximized=12
TitleEdgeRightMaximized=6
TitleBorderLeft=6
TitleBorderRight=8
TitleHeight=26
ButtonWidth=22
ButtonWidthMinimize=22
ButtonWidthMaximizeRestore=22
ButtonWidthClose=22
ButtonHeight=22
ButtonSpacing=6
ButtonMarginTop=2
ButtonMarginTopMaximized=2
PaddingLeft=0
PaddingRight=0
PaddingTop=0
PaddingBottom=0
"""
    write("aurorae/themes/kaveri/kaverirc", rc)
    write(
        "aurorae/themes/kaveri/metadata.desktop",
        "[Desktop Entry]\n"
        "Name=Kaveri\n"
        "Comment=Calm river-stone window decoration for KDE Plasma 6\n"
        "X-KDE-PluginInfo-Name=kaveri\n"
        "X-KDE-PluginInfo-Version=2.0.0\n"
        "X-KDE-PluginInfo-Author=mukund-buddy\n"
        "X-KDE-PluginInfo-License=LGPL-2.1-or-later\n"
        "X-KDE-PluginInfo-Website=https://github.com/mukund-buddy\n",
    )


# ---------------------------------------------------------------- icons

def icon_folder(p: dict, kind: str = "plain") -> str:
    tab, body, hi, paper = p["base"], p["fold"], p["hi"], p["paper"]
    ink, stone = p["bg"], p["stone"]
    s = [
        f'<path d="M4 16 Q4 12 8 12 H24 L30 20 H56 Q60 20 60 24 V28 H4 Z" fill="{tab}"/>',
        f'<rect x="4" y="24" width="56" height="32" rx="6" fill="{body}"/>',
        rect(4, 24, 56, 1, hi, ' opacity="0.35"'),
    ]
    cx, cy = 32, 41
    if kind == "plain":
        s += [
            f'<path d="M14 42 Q21 37 28 42 T42 42 T52 41" fill="none" stroke="{hi}" stroke-width="2" opacity="0.45"/>',
            f'<path d="M18 48 Q24 44 30 48 T42 48" fill="none" stroke="{hi}" stroke-width="2" opacity="0.22"/>',
        ]
    elif kind == "documents":
        s += [f'<rect x="22" y="28" width="20" height="24" rx="2" fill="{paper}"/>']
        for yy in (33, 38, 43, 48):
            s.append(rect(26, yy, 12, 2, ink))
    elif kind == "downloads":
        s += [rect(30, 28, 4, 14, paper), f'<path d="M24 40 L32 50 L40 40 Z" fill="{paper}"/>', rect(24, 52, 16, 3, paper)]
    elif kind == "music":
        s += [f'<circle cx="26" cy="47" r="5" fill="{paper}"/>', rect(29, 32, 4, 15, paper),
              f'<path d="M33 32 Q40 32 42 38 L42 33 Q39 29 33 29 Z" fill="{paper}"/>']
    elif kind == "pictures":
        s += [f'<rect x="20" y="29" width="24" height="21" rx="2" fill="{paper}"/>',
              f'<circle cx="26" cy="35" r="3" fill="{tab}"/>',
              f'<path d="M20 50 L29 39 L35 45 L38 41 L44 50 Z" fill="{tab}"/>']
    elif kind == "videos":
        s += [f'<rect x="19" y="29" width="26" height="21" rx="2" fill="{paper}"/>',
              f'<path d="M28 34 L39 39.5 L28 45 Z" fill="{tab}"/>']
    elif kind == "templates":
        for xx, yy in ((21, 30), (35, 30), (21, 42), (35, 42)):
            s.append(f'<rect x="{xx}" y="{yy}" width="9" height="8" rx="1.5" fill="{paper}"/>')
    elif kind == "publicshare":
        s += [f'<circle cx="23" cy="42" r="4" fill="{paper}"/>',
              f'<circle cx="39" cy="31" r="4" fill="{paper}"/>',
              f'<circle cx="41" cy="49" r="4" fill="{paper}"/>',
              f'<path d="M26 40 L36 33 M26 44 L37 47" stroke="{paper}" stroke-width="2" fill="none"/>']
    elif kind == "desktop":
        s += [f'<rect x="19" y="29" width="26" height="17" rx="2" fill="{paper}"/>',
              rect(22, 32, 20, 11, tab), rect(27, 47, 10, 2, paper), rect(23, 50, 18, 2, paper)]
    elif kind == "files":
        s += [f'<circle cx="30" cy="39" r="9" fill="none" stroke="{paper}" stroke-width="3"/>',
              f'<path d="M37 46 L46 55" stroke="{paper}" stroke-width="4" stroke-linecap="round"/>']
    return "\n".join(s)


def icon_page(p: dict, kind: str) -> str:
    paper, fold, ink = p["paper"], p["surface2"], p["bg"]
    accent, stone = p["base"], p["stone"]
    s = [f'<path d="M18 7 H37 L46 16 V57 H18 Z" fill="{paper}"/>',
         f'<path d="M37 7 L46 16 H37 Z" fill="{fold}"/>',
         f'<rect x="18" y="7" width="28" height="50" rx="2" fill="none" stroke="{stone}" stroke-width="1" opacity="0.55"/>']
    if kind == "text":
        for yy in (24, 31, 38, 45, 52):
            s.append(rect(23, yy, 17 - (4 if yy == 52 else 0), 2, ink))
    elif kind == "script":
        s += [f'<path d="M23 25 L29 31 L23 37 M32 37 H40" stroke="{ink}" stroke-width="3" fill="none" stroke-linecap="round"/>',
              rect(23, 45, 17, 2, ink)]
    elif kind == "pdf":
        s += [rect(23, 24, 17, 2, ink), rect(23, 30, 13, 2, ink),
              f'<rect x="18" y="44" width="28" height="9" fill="{p["error"]}"/>',
              rect(23, 47, 6, 3, p["bright"]), rect(32, 47, 8, 3, p["bright"])]
    elif kind == "image":
        s += [f'<rect x="22" y="25" width="20" height="16" rx="2" fill="{ink}"/>',
              f'<circle cx="27" cy="30" r="2.5" fill="{p["warn"]}"/>',
              f'<path d="M22 41 L29 33 L34 38 L37 35 L42 41 Z" fill="{accent}"/>']
    elif kind == "video":
        s += [f'<rect x="21" y="24" width="22" height="18" rx="2" fill="{ink}"/>',
              f'<path d="M28 28 L37 33 L28 38 Z" fill="{p["paper"]}"/>',
              rect(21, 45, 22, 7, ink), rect(24, 47, 3, 3, accent), rect(30, 47, 3, 3, accent), rect(36, 47, 3, 3, accent)]
    elif kind == "audio":
        s += [f'<circle cx="26" cy="45" r="4" fill="{ink}"/>', rect(29, 24, 3, 18, ink),
              f'<path d="M32 24 Q39 25 40 31 L40 27 Q38 22 32 22 Z" fill="{ink}"/>']
    elif kind == "archive":
        s += [rect(23, 24, 16, 2, ink), rect(23, 30, 16, 2, ink),
              f'<path d="M28 20 H36 V46 H28 Z" fill="{accent}"/>']
        for yy in (24, 29, 34):
            s.append(rect(31, yy, 2, 3, ink))
    elif kind == "executable":
        s += [f'<circle cx="32" cy="34" r="7" fill="none" stroke="{ink}" stroke-width="4"/>']
        for dx, dy, w, h in ((30, 22, 4, 6), (30, 40, 4, 6), (20, 32, 6, 4), (38, 32, 6, 4)):
            s.append(rect(dx, dy, w, h, ink))
        s.append(rect(24, 47, 16, 2, ink))
    return "\n".join(s)


def icon_trash(p: dict, full: bool) -> str:
    s = []
    if full:
        s += [rect(20, 6, 6, 8, p["paper"]), rect(30, 4, 7, 10, p["paper"]), rect(40, 8, 5, 6, p["paper"])]
    s += [rect(12, 13, 40, 6, p["base"]), rect(26, 9, 12, 4, p["base"]),
          f'<rect x="16" y="19" width="32" height="38" rx="4" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1.5"/>']
    for xx in (23, 30, 37, 44):
        s.append(rect(xx, 25, 2, 26, p["border_hi"]))
    return "\n".join(s)


def icon_home(p: dict) -> str:
    return "\n".join([
        f'<path d="M5 29 L32 7 L59 29" fill="none" stroke="{p["base"]}" stroke-width="4" stroke-linecap="round" stroke-linejoin="round"/>',
        f'<path d="M11 27 V56 H53 V27" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1.5"/>',
        f'<rect x="26" y="40" width="12" height="16" rx="2" fill="{p["base"]}"/>',
        rect(16, 34, 6, 6, p["hi"], ' opacity="0.55"'),
    ])


def icon_drive(p: dict, kind: str) -> str:
    body, ink, accent, stone = p["surface3"], p["bg"], p["base"], p["stone"]
    if kind == "disk":
        s = [f'<rect x="8" y="19" width="48" height="30" rx="4" fill="{body}" stroke="{stone}" stroke-width="1.5"/>',
             rect(14, 26, 22, 11, p["surface2"]), f'<circle cx="46" cy="31" r="3" fill="{p["ok"]}"/>',
             rect(14, 42, 34, 2, p["border_hi"])]
    elif kind == "usb":
        s = [rect(26, 4, 12, 7, accent), f'<rect x="20" y="11" width="24" height="43" rx="4" fill="{body}" stroke="{stone}" stroke-width="1.5"/>',
             rect(26, 18, 12, 10, p["surface2"]), f'<rect x="28" y="36" width="8" height="12" rx="1" fill="{accent}"/>']
    else:  # optical
        s = [f'<circle cx="32" cy="32" r="21" fill="{body}" stroke="{stone}" stroke-width="1.5"/>',
             f'<circle cx="32" cy="32" r="6" fill="{ink}"/>',
             f'<path d="M20 20 A17 17 0 0 1 44 20" fill="none" stroke="{accent}" stroke-width="3"/>',
             f'<path d="M20 44 A17 17 0 0 0 44 44" fill="none" stroke="{p["hi"]}" stroke-width="2" opacity="0.5"/>']
    return "\n".join(s)


def icon_network(p: dict, kind: str) -> str:
    body, accent, ink = p["surface3"], p["base"], p["bg"]
    if kind == "wifi":
        return "\n".join([
            f'<path d="M12 26 Q32 8 52 26" fill="none" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>',
            f'<path d="M19 34 Q32 22 45 34" fill="none" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>',
            f'<path d="M26 42 Q32 36 38 42" fill="none" stroke="{accent}" stroke-width="4" stroke-linecap="round"/>',
            f'<circle cx="32" cy="50" r="4" fill="{p["hi"]}"/>',
        ])
    if kind == "plug":
        return "\n".join([
            f'<rect x="10" y="14" width="44" height="22" rx="5" fill="{body}" stroke="{p["stone"]}" stroke-width="1.5"/>',
            rect(18, 20, 6, 10, accent), rect(28, 20, 6, 10, accent),
            rect(38, 20, 6, 10, accent), rect(28, 36, 8, 14, accent), rect(24, 50, 16, 4, accent)])
    # server / workgroup
    return "\n".join([
        f'<rect x="12" y="12" width="40" height="16" rx="3" fill="{body}" stroke="{p["stone"]}" stroke-width="1.5"/>',
        f'<rect x="12" y="34" width="40" height="16" rx="3" fill="{body}" stroke="{p["stone"]}" stroke-width="1.5"/>',
        f'<circle cx="44" cy="20" r="2.5" fill="{p["ok"]}"/>',
        f'<circle cx="44" cy="42" r="2.5" fill="{p["ok"]}"/>',
        rect(19, 18, 18, 3, p["secondary"]), rect(19, 40, 18, 3, p["secondary"]),
    ])


def icon_status(p: dict, kind: str) -> str:
    ink = p["bg"]
    if kind == "info":
        return (f'<circle cx="32" cy="32" r="24" fill="{p["info"]}"/>'
                + f'<circle cx="32" cy="20" r="3.5" fill="{ink}"/>'
                + f'<rect x="29" y="28" width="6" height="18" rx="2" fill="{ink}"/>')
    if kind == "warning":
        return (f'<path d="M32 8 L60 55 H4 Z" fill="{p["warn"]}" stroke="{p["warn"]}" stroke-width="4" stroke-linejoin="round"/>'
                + rect(29, 23, 6, 16, ink) + f'<circle cx="32" cy="46" r="3.5" fill="{ink}"/>')
    if kind == "error":
        return (f'<path d="M20 6 H44 L58 20 V44 L44 58 H20 L6 44 V20 Z" fill="{p["error"]}"/>'
                + f'<path d="M24 24 L40 40 M40 24 L24 40" stroke="{ink}" stroke-width="6" stroke-linecap="round"/>')
    if kind == "question":
        return (f'<circle cx="32" cy="32" r="24" fill="{p["base"]}"/>'
                + f'<path d="M24 24 Q24 14 32 14 Q40 14 40 23 Q40 29 32 32 V36" fill="none" stroke="{ink}" stroke-width="5" stroke-linecap="round"/>'
                + f'<circle cx="32" cy="46" r="3" fill="{ink}"/>')
    return ""


def icon_volume(p: dict, level: str) -> str:
    ink = p["bg"]
    s = [f'<path d="M8 26 H18 L30 16 V48 L18 38 H8 Z" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1.5" stroke-linejoin="round"/>']
    if level == "muted":
        s.append(f'<path d="M38 26 L50 38 M50 26 L38 38" stroke="{p["error"]}" stroke-width="4" stroke-linecap="round"/>')
    else:
        waves = {"low": [(38, 30, 6)], "medium": [(38, 27, 10), (38, 34, 7)], "high": [(38, 24, 16), (38, 30, 12), (38, 36, 8)]}[level]
        for x, y, h in waves:
            s.append(f'<path d="M{x} {32 - h // 2} Q{x + 8} 32 {x} {32 + h // 2}" fill="none" stroke="{p["base"]}" stroke-width="4" stroke-linecap="round"/>')
    return "\n".join(s)


def icon_battery(p: dict, level: str) -> str:
    color = {"full": p["ok"], "good": p["ok"], "low": p["warn"], "caution": p["error"]}[level]
    widths = {"full": 40, "good": 28, "low": 14, "caution": 7}
    return "\n".join([
        f'<rect x="7" y="20" width="46" height="24" rx="4" fill="none" stroke="{p["stone"]}" stroke-width="3"/>',
        f'<rect x="54" y="27" width="4" height="10" rx="1" fill="{p["stone"]}"/>',
        f'<rect x="12" y="25" width="{widths[level]}" height="14" rx="1.5" fill="{color}"/>',
    ])


def icon_terminal(p: dict) -> str:
    ink, accent = p["bg"], p["base"]
    return "\n".join([
        f'<rect x="6" y="10" width="52" height="44" rx="6" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1.5"/>',
        f'<rect x="6" y="10" width="52" height="9" rx="6" fill="{p["surface2"]}"/>',
        rect(6, 15, 52, 4, p["surface2"]),
        rect(12, 13, 4, 3, p["base"]), rect(19, 13, 4, 3, p["secondary"]), rect(26, 13, 4, 3, p["hi"]),
        f'<path d="M15 30 L23 36 L15 42" fill="none" stroke="{accent}" stroke-width="3.5" stroke-linecap="round" stroke-linejoin="round"/>',
        rect(28, 39, 10, 4, p["paper"]),
        rect(15, 47, 26, 2, p["border_hi"]),
    ])


def icon_editor(p: dict) -> str:
    ink = p["bg"]
    return "\n".join([
        f'<path d="M16 7 H36 L45 16 V50 H16 Z" fill="{p["paper"]}"/>',
        f'<path d="M36 7 L45 16 H36 Z" fill="{p["surface2"]}"/>',
        rect(22, 24, 15, 2, ink), rect(22, 30, 17, 2, ink), rect(22, 36, 11, 2, ink),
        f'<path d="M37 48 L52 33 L57 38 L42 53 Z" fill="{p["base"]}"/>',
        f'<path d="M52 33 L57 38 L60 35 L55 30 Z" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1"/>',
        f'<path d="M37 48 L42 53 L34 55 Z" fill="{p["warn"]}"/>',
    ])


def icon_settings(p: dict) -> str:
    s = [f'<rect x="6" y="6" width="52" height="52" rx="12" fill="{p["surface3"]}" stroke="{p["stone"]}" stroke-width="1.5"/>']
    for y, kx in ((20, 24), (32, 42), (44, 30)):
        s.append(rect(15, y - 1, 34, 2, p["border_hi"]))
        s.append(f'<circle cx="{kx}" cy="{y}" r="5" fill="{p["base"]}" stroke="{p["surface3"]}" stroke-width="2"/>')
    return "\n".join(s)


def icon_store(p: dict) -> str:
    return "\n".join([
        f'<path d="M20 20 Q20 9 32 9 Q44 9 44 20" fill="none" stroke="{p["base"]}" stroke-width="3.5" stroke-linecap="round"/>',
        f'<rect x="10" y="18" width="44" height="39" rx="7" fill="{p["fold"]}" stroke="{p["stone"]}" stroke-width="1.5"/>',
        rect(10, 26, 44, 1, p["hi"], ' opacity="0.28"'),
        f'<path d="M20 34 Q26 30 32 34 T44 34" fill="none" stroke="{p["base"]}" stroke-width="3" stroke-linecap="round"/>',
        f'<path d="M24 43 Q28 40 32 43 T40 43" fill="none" stroke="{p["hi"]}" stroke-width="2.5" stroke-linecap="round" opacity="0.55"/>',
    ])


def icon_start(p: dict) -> str:
    return "\n".join([
        f'<rect x="6" y="13" width="52" height="38" rx="19" fill="{p["fold"]}" stroke="{p["base"]}" stroke-width="2"/>',
        f'<path d="M17 31 Q23 26 29 31 T41 31 T50 30" fill="none" stroke="{p["hi"]}" stroke-width="3" stroke-linecap="round"/>',
        f'<path d="M21 40 Q26 36 31 40 T41 40" fill="none" stroke="{p["base"]}" stroke-width="3" stroke-linecap="round"/>',
        f'<circle cx="45" cy="23" r="3" fill="{p["warn"]}"/>',
    ])


ICON_SPECS = {
    "folder": ("places", lambda p: icon_folder(p, "plain")),
    "inode-directory": ("places", lambda p: icon_folder(p, "plain")),
    "folder-kaveri": ("places", lambda p: icon_folder(p, "plain")),
    "folder-documents": ("places", lambda p: icon_folder(p, "documents")),
    "folder-download": ("places", lambda p: icon_folder(p, "downloads")),
    "folder-downloads": ("places", lambda p: icon_folder(p, "downloads")),
    "folder-music": ("places", lambda p: icon_folder(p, "music")),
    "folder-pictures": ("places", lambda p: icon_folder(p, "pictures")),
    "folder-videos": ("places", lambda p: icon_folder(p, "videos")),
    "folder-templates": ("places", lambda p: icon_folder(p, "templates")),
    "folder-publicshare": ("places", lambda p: icon_folder(p, "publicshare")),
    "folder-desktop": ("places", lambda p: icon_folder(p, "desktop")),
    "user-home": ("places", icon_home),
    "user-trash": ("places", lambda p: icon_trash(p, False)),
    "user-trash-full": ("places", lambda p: icon_trash(p, True)),
    "network-workgroup": ("places", lambda p: icon_network(p, "workgroup")),
    "network-server": ("places", lambda p: icon_network(p, "workgroup")),
    "network-wired": ("places", lambda p: icon_network(p, "plug")),
    "network-wireless": ("places", lambda p: icon_network(p, "wifi")),
    "text-x-generic": ("mimetypes", lambda p: icon_page(p, "text")),
    "text-markdown": ("mimetypes", lambda p: icon_page(p, "text")),
    "text-plain": ("mimetypes", lambda p: icon_page(p, "text")),
    "text-x-script": ("mimetypes", lambda p: icon_page(p, "script")),
    "application-pdf": ("mimetypes", lambda p: icon_page(p, "pdf")),
    "image-x-generic": ("mimetypes", lambda p: icon_page(p, "image")),
    "video-x-generic": ("mimetypes", lambda p: icon_page(p, "video")),
    "video-mp4": ("mimetypes", lambda p: icon_page(p, "video")),
    "audio-x-generic": ("mimetypes", lambda p: icon_page(p, "audio")),
    "audio-mpeg": ("mimetypes", lambda p: icon_page(p, "audio")),
    "application-x-archive": ("mimetypes", lambda p: icon_page(p, "archive")),
    "application-zip": ("mimetypes", lambda p: icon_page(p, "archive")),
    "application-x-compressed-tar": ("mimetypes", lambda p: icon_page(p, "archive")),
    "application-x-executable": ("mimetypes", lambda p: icon_page(p, "executable")),
    "application-x-desktop": ("mimetypes", lambda p: icon_page(p, "text")),
    "drive-harddisk": ("devices", lambda p: icon_drive(p, "disk")),
    "drive-removable-media": ("devices", lambda p: icon_drive(p, "usb")),
    "media-optical": ("devices", lambda p: icon_drive(p, "optical")),
    "computer": ("devices", lambda p: icon_drive(p, "disk")),
    "battery": ("devices", lambda p: icon_battery(p, "good")),
    "dialog-information": ("status", lambda p: icon_status(p, "info")),
    "dialog-warning": ("status", lambda p: icon_status(p, "warning")),
    "dialog-error": ("status", lambda p: icon_status(p, "error")),
    "dialog-question": ("status", lambda p: icon_status(p, "question")),
    "audio-volume-high": ("status", lambda p: icon_volume(p, "high")),
    "audio-volume-medium": ("status", lambda p: icon_volume(p, "medium")),
    "audio-volume-low": ("status", lambda p: icon_volume(p, "low")),
    "audio-volume-muted": ("status", lambda p: icon_volume(p, "muted")),
    "battery-full": ("status", lambda p: icon_battery(p, "full")),
    "battery-good": ("status", lambda p: icon_battery(p, "good")),
    "battery-low": ("status", lambda p: icon_battery(p, "low")),
    "battery-caution": ("status", lambda p: icon_battery(p, "caution")),
    "system-file-manager": ("apps", lambda p: icon_folder(p, "files")),
    "dolphin": ("apps", lambda p: icon_folder(p, "files")),
    "org.kde.dolphin": ("apps", lambda p: icon_folder(p, "files")),
    "utilities-terminal": ("apps", icon_terminal),
    "konsole": ("apps", icon_terminal),
    "org.kde.konsole": ("apps", icon_terminal),
    "accessories-text-editor": ("apps", icon_editor),
    "kate": ("apps", icon_editor),
    "org.kde.kate": ("apps", icon_editor),
    "systemsettings": ("apps", icon_settings),
    "preferences-system": ("apps", icon_settings),
    "org.kde.systemsettings": ("apps", icon_settings),
    "plasmadiscover": ("apps", icon_store),
    "org.kde.discover": ("apps", icon_store),
    "system-software-update": ("apps", icon_store),
    "kubuntu-manage-software": ("apps", icon_store),
    "start-here-kaveri": ("apps", icon_start),
}

CONTEXT_NAMES = {
    "apps": "Applications",
    "places": "Places",
    "mimetypes": "MimeTypes",
    "devices": "Devices",
    "status": "Status",
}


def build_icons(p: dict) -> None:
    sizes = [16, 22, 24, 32, 48, 64, 96, 128, 256]
    dirs: list[tuple[str, str, int, str]] = []
    rendered = {name: body(p) for name, (_ctx, body) in ICON_SPECS.items()}

    for size in sizes:
        for ctx in CONTEXT_NAMES:
            dirs.append((f"{size}x{size}/{ctx}", ctx, size, "Fixed"))
        for name, (ctx, _fn) in ICON_SPECS.items():
            rel = f"icons/kaveri/{size}x{size}/{ctx}/{name}.svg"
            write(rel, f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
                       f'viewBox="0 0 64 64" shape-rendering="geometricPrecision">\n'
                       f'{rendered[name]}\n</svg>\n')
    for ctx in CONTEXT_NAMES:
        dirs.append((f"scalable/{ctx}", ctx, 64, "Scalable"))
    for name, (ctx, _fn) in ICON_SPECS.items():
        write(f"icons/kaveri/scalable/{ctx}/{name}.svg",
              f'<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64" '
              f'viewBox="0 0 64 64" shape-rendering="geometricPrecision">\n'
              f'{rendered[name]}\n</svg>\n')

    index = [
        "[Icon Theme]", "Name=Kaveri",
        "Comment=Calm river-stone icons on a Breeze base",
        "Inherits=breeze-dark,breeze,hicolor",
        "Directories=" + ",".join(d for d, *_ in dirs), "",
    ]
    for dpath, ctx, size, kind in dirs:
        index += [f"[{dpath}]", f"Size={size}", f"Type={kind}",
                  f"Context={CONTEXT_NAMES[ctx]}"]
        if kind == "Scalable":
            index += ["MinSize=16", "MaxSize=512"]
        index.append("")
    index += ["[Icon Theme]", "Hidden=false"] if False else []
    write("icons/kaveri/index.theme", "\n".join(index).rstrip() + "\n")


# ---------------------------------------------------------------- konsole

def ansi_palette() -> dict[int, str]:
    return {
        0: oklch(62.5, 0.012, 158),
        1: oklch(64, 0.090, 27),
        2: oklch(68, 0.062, 150),
        3: oklch(78, 0.080, 78),
        4: oklch(68, 0.052, 235),
        5: oklch(70, 0.058, 330),
        6: oklch(72, 0.058, 190),
        7: oklch(82, 0.010, 158),
        8: oklch(68, 0.010, 158),
        9: oklch(74, 0.095, 27),
        10: oklch(78, 0.065, 150),
        11: oklch(86, 0.075, 78),
        12: oklch(78, 0.055, 235),
        13: oklch(80, 0.060, 330),
        14: oklch(82, 0.055, 190),
        15: oklch(92, 0.006, 158),
    }


def build_konsole(p: dict, t: dict, ansi: dict[int, str]) -> None:
    lines = ["[Background]", f"Color={rgb_csv(p['bg'])}",
             "[BackgroundIntense]", f"Color={rgb_csv(t['id'] and p['surface'])}",
             "[BackgroundFaint]", f"Color={rgb_csv(p['bg'])}",
             "[Foreground]", f"Color={rgb_csv(p['text'])}",
             "[ForegroundIntense]", f"Color={rgb_csv(p['bright'])}",
             "[ForegroundFaint]", f"Color={rgb_csv(p['secondary'])}"]
    for i in range(16):
        lines += [f"[Color{i}]", f"Color={rgb_csv(ansi[i])}"]
        lines += [f"[Color{i}Intense]", f"Color={rgb_csv(ansi[i])}"]
        lines += [f"[Color{i}Faint]", f"Color={rgb_csv(blend(ansi[i], p['bg'], 0.55))}"]
    lines += ["[Cursor]", f"Color={rgb_csv(p['base'])}", "[Transparency]", "Enabled=false"]
    write(f"konsole/{t['name']}.colorscheme", "\n".join(lines) + "\n")
    profile = f"""[Appearance]
ColorScheme={t['name']}
Font={t['fonts']['mono']},{t['fonts']['mono_size']},-1,5,400,0,0,0,0,0
BoldIntense=false
LineSpacing=0

[Cursor Options]
CursorShape=0
UseCustomCursorColor=true
CustomCursorColor={rgb_csv(p['base'])}
BlinkingCursorEnabled=true

[General]
Name={t['name']}
Parent=FALLBACK/
TerminalMargin=6
TerminalCenter=false

[Scrolling]
HistoryMode=1
HistorySize=10000
ScrollBarPosition=2
ShowTerminalSizeHint=false
"""
    write(f"konsole/{t['name']}.profile", profile)


# ---------------------------------------------------------------- gtk

def build_gtk(p: dict, t: dict) -> None:
    css = f"""/* Kaveri — GTK3/GTK4 palette generated from tokens.json. Do not edit by hand. */
@define-color theme_bg_color {p['bg']};
@define-color theme_fg_color {p['text']};
@define-color theme_base_color {p['surface']};
@define-color theme_text_color {p['text']};
@define-color theme_selected_bg_color {p['base']};
@define-color theme_selected_fg_color {p['on_accent']};
@define-color insensitive_bg_color {p['surface2']};
@define-color insensitive_fg_color {p['disabled']};
@define-color borders {p['border']};
@define-color unfocused_borders {p['border']};
@define-color headerbar_bg_color {p['surface2']};
@define-color headerbar_fg_color {p['text']};
@define-color card_bg_color {p['surface2']};
@define-color accent_bg_color {p['base']};
@define-color accent_fg_color {p['on_accent']};
@define-color accent_color {p['hi']};
@define-color destructive_bg_color {p['error']};
@define-color success_bg_color {p['ok']};
@define-color warning_bg_color {p['warn']};
@define-color error_bg_color {p['error']};
@define-color window_bg_color {p['bg']};
@define-color window_fg_color {p['text']};
@define-color view_bg_color {p['surface']};
@define-color view_fg_color {p['text']};
@define-color sidebar_bg_color {p['surface2']};
@define-color sidebar_fg_color {p['text']};
@define-color popover_bg_color {p['surface3']};
@define-color popover_fg_color {p['text']};
@define-color dialog_bg_color {p['surface']};
@define-color dialog_fg_color {p['text']};

window, .background {{ background-color: {p['bg']}; color: {p['text']}; }}
headerbar {{ background-color: {p['surface2']}; border-bottom: 1px solid {p['border']}; }}
button {{ border-radius: 6px; border: 1px solid {p['border']}; background-color: {p['surface2']}; }}
button:hover {{ background-color: {p['surface3']}; border-color: {p['border_hi']}; }}
button:checked, button:active {{ background-color: {p['selection']}; }}
entry, spinbutton, textview text {{ border-radius: 6px; border: 1px solid {p['border']}; }}
selection, *:selected {{ background-color: {p['selection']}; color: {p['bright']}; }}
"""
    write("gtk-3.0/gtk.css", css)
    write("gtk-4.0/gtk.css", css)
    settings = f"""[Settings]
gtk-theme-name=Breeze
gtk-icon-theme-name=kaveri
gtk-font-name={t['fonts']['ui']} {t['fonts']['ui_size']}
gtk-cursor-theme-name=breeze_cursors
gtk-cursor-theme-size=24
gtk-application-prefer-dark-theme=1
gtk-decoration-layout=icon:minimize,maximize,close
"""
    write("gtk-3.0/settings.ini", settings)
    write("gtk-4.0/settings.ini", settings)
    write("gtk-2.0/gtkrc", f'gtk-theme-name="Breeze"\ngtk-icon-theme-name="kaveri"\n'
                          f'gtk-font-name="{t["fonts"]["ui"]} {t["fonts"]["ui_size"]}"\n')
    write("fontconfig/fonts.conf", """<?xml version="1.0"?>
<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">
<fontconfig>
  <!-- Kaveri: crisp text at 1366x768 without thickening the strokes. -->
  <match target="font">
    <edit name="antialias" mode="assign"><bool>true</bool></edit>
    <edit name="hinting" mode="assign"><bool>true</bool></edit>
    <edit name="hintstyle" mode="assign"><const>hintslight</const></edit>
    <edit name="rgba" mode="assign"><const>rgb</const></edit>
    <edit name="lcdfilter" mode="assign"><const>lcddefault</const></edit>
  </match>
</fontconfig>
""")


# ---------------------------------------------------------------- shell prompt

def build_shell(p: dict, t: dict) -> None:
    def ansi(h: str) -> str:
        return ";".join(str(int(h.lstrip("#")[i:i + 2], 16)) for i in (0, 2, 4))

    prompt = (
        rf"PS1='\[\e[38;2;{ansi(p['base'])}m\]◆ "
        rf"\[\e[38;2;{ansi(p['text'])}m\]\u "
        rf"\[\e[38;2;{ansi(p['secondary'])}m\]\w "
        rf"\[\e[38;2;{ansi(p['base'])}m\]❯ \[\e[0m\]'"
    )
    ls_colors = ":".join([
        "di=38;2;" + ansi(p["base"]),
        "ln=38;2;" + ansi(p["hi"]),
        "ex=38;2;" + ansi(p["ok"]),
        "pi=38;2;" + ansi(p["warn"]),
        "so=38;2;" + ansi(p["warn"]),
        "bd=38;2;" + ansi(p["warn"]) + ";1",
        "cd=38;2;" + ansi(p["warn"]) + ";1",
        "or=38;2;" + ansi(p["error"]),
        "mi=38;2;" + ansi(p["error"]),
        "*.tar=38;2;" + ansi(p["warn"]),
        "*.gz=38;2;" + ansi(p["warn"]),
        "*.zip=38;2;" + ansi(p["warn"]),
        "*.png=38;2;" + ansi(p["info"]),
        "*.jpg=38;2;" + ansi(p["info"]),
        "*.svg=38;2;" + ansi(p["info"]),
        "*.mp3=38;2;" + ansi(p["secondary"]),
        "*.mp4=38;2;" + ansi(p["secondary"]),
        "*.pdf=38;2;" + ansi(p["error"]),
    ])
    shell = f"""# Kaveri prompt — sourced from ~/.bashrc for interactive shells only.
# Generated from tokens.json; safe to remove with the marker block in .bashrc.
if [ -t 1 ] && [ -n "${{PS1-}}" ]; then
    {prompt}
    export LS_COLORS="{ls_colors}"
fi
"""
    write("shell/shell.sh", shell)
    write("shell/README.txt",
          "Copy shell.sh to ~/.config/kaveri/shell.sh and source it from .bashrc.\n"
          "It is guarded with [ -t 1 ] and only changes PS1 + LS_COLORS.\n")


# ---------------------------------------------------------------- wallpaper

def build_wallpaper(p: dict, t: dict) -> None:
    """Kaveri 2.0 Dawn Gorge: layered misty ridges, warm celadon glow, winding river.

    Drawn at 2x and downsampled with post-resize grain and JPEG quality 94
    for zero gradient banding on 1366x768 and 1920x1080 panels.
    """
    from PIL import Image, ImageDraw, ImageFilter

    def c255(h: str):
        return tuple(round(v * 255) for v in hex_rgb(h))

    os.makedirs(os.path.join(DIST, "wallpapers/kaveri/contents/images"), exist_ok=True)
    SS = 2
    for W, H in ((1366, 768), (1920, 1080)):
        w, h = W * SS, H * SS
        img = Image.new("RGB", (w, h))
        d = ImageDraw.Draw(img)
        hz = int(h * 0.62)

        # Sky gradient: deep obsidian-pine at zenith -> misty celadon dusk at horizon
        sky_top = c255(blend(p["bg"], "#0b100d", 0.35))
        sky_mid = c255(blend(p["surface"], p["surface3"], 0.45))
        sky_hz = c255(blend(p["surface3"], p["hi"], 0.34))
        for y in range(hz):
            t_y = y / hz
            if t_y < 0.55:
                f = (t_y / 0.55) ** 1.4
                col = tuple(round(a + (b - a) * f) for a, b in zip(sky_top, sky_mid))
            else:
                f = ((t_y - 0.55) / 0.45) ** 1.3
                col = tuple(round(a + (b - a) * f) for a, b in zip(sky_mid, sky_hz))
            d.line([(0, y), (w, y)], fill=col)

        # Subtle stars / high-altitude pinpoints in upper sky (very faint)
        stars = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        sd = ImageDraw.Draw(stars)
        star_col = c255(p["bright"])
        for i in range(38):
            sx = int(((i * 397 + 113) % 1000) / 1000 * w)
            sy = int(((i * 223 + 47) % 1000) / 1000 * (hz * 0.58))
            r_s = SS * (0.9 if i % 5 == 0 else 0.55)
            alpha = 42 if i % 4 == 0 else 22
            sd.ellipse([sx - r_s, sy - r_s, sx + r_s, sy + r_s], fill=star_col + (alpha,))
        img = Image.alpha_composite(img.convert("RGBA"), stars).convert("RGB")

        # Broad atmospheric dawn bloom right-of-center (kept subtle behind widgets)
        sun_x, sun_y = int(w * 0.66), hz - int(h * 0.115)
        glow = Image.new("L", (w, h), 0)
        gd = ImageDraw.Draw(glow)
        gd.ellipse([sun_x - int(w * 0.38), sun_y - int(h * 0.28),
                    sun_x + int(w * 0.38), sun_y + int(h * 0.28)], fill=135)
        glow = glow.filter(ImageFilter.GaussianBlur(int(h * 0.13)))
        tint = Image.new("RGB", (w, h), c255(blend(p["hi"], p["base"], 0.35)))
        img = Image.composite(tint, img, glow.point(lambda v: int(v * 0.40)))

        # Crisp pale dawn moon/sun orb + soft inner halo
        halo = Image.new("L", (w, h), 0)
        hd = ImageDraw.Draw(halo)
        hr = int(h * 0.15)
        hd.ellipse([sun_x - hr, sun_y - hr, sun_x + hr, sun_y + hr], fill=105)
        halo = halo.filter(ImageFilter.GaussianBlur(int(h * 0.055)))
        img = Image.composite(
            Image.new("RGB", (w, h), c255(blend(p["bright"], p["hi"], 0.45))),
            img, halo.point(lambda v: int(v * 0.58)))

        disc = Image.new("L", (w, h), 0)
        dd = ImageDraw.Draw(disc)
        dr = int(h * 0.022)
        dd.ellipse([sun_x - dr, sun_y - dr, sun_x + dr, sun_y + dr], fill=245)
        disc = disc.filter(ImageFilter.GaussianBlur(SS * 0.8))
        img = Image.composite(
            Image.new("RGB", (w, h), c255(blend(p["bright"], p["hi"], 0.22))),
            img, disc)

        def add_mist(y_center, band_h, strength):
            nonlocal img
            mist = Image.new("L", (w, h), 0)
            md = ImageDraw.Draw(mist)
            md.rectangle([0, y_center - band_h, w, y_center + band_h], fill=strength)
            mist = mist.filter(ImageFilter.GaussianBlur(int(band_h * 0.85)))
            m_col = Image.new("RGB", (w, h), c255(blend(p["hi"], p["surface3"], 0.55)))
            img = Image.composite(m_col, img, mist)

        def ridge(base_y, amp, phase, freq1, freq2, color, blur, rim=None, valley_dip=0.0):
            nonlocal img
            layer = Image.new("RGBA", (w, h), (0, 0, 0, 0))
            ld = ImageDraw.Draw(layer)
            pts = []
            for x in range(0, w + SS, SS):
                fx = x / w
                dip = valley_dip * math.exp(-((fx - 0.64) / 0.20) ** 2)
                yy = base_y - int(amp * (
                    0.50 + 0.38 * math.sin(fx * freq1 + phase)
                    + 0.16 * math.cos(fx * freq2 + phase * 1.9)
                    - dip
                ))
                pts.append((x, yy))
            poly = pts + [(w, hz + int(h * 0.08)), (0, hz + int(h * 0.08))]
            ld.polygon(poly, fill=c255(color) + (255,))
            layer = layer.filter(ImageFilter.GaussianBlur(blur))
            img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")
            if rim:
                rl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
                rd = ImageDraw.Draw(rl)
                rd.line(pts, fill=c255(rim) + (95,), width=SS)
                rl = rl.filter(ImageFilter.GaussianBlur(SS * 0.7))
                img = Image.alpha_composite(img.convert("RGBA"), rl).convert("RGB")

        # Far misty range + valley mist + closer silhouetted ridges
        ridge(hz - int(h * 0.055), h * 0.135, 0.7, 3.8, 9.2,
              blend(p["surface2"], p["surface3"], 0.65), SS * 1.6,
              blend(p["hi"], p["surface3"], 0.50), valley_dip=0.45)
        add_mist(hz - int(h * 0.045), int(h * 0.045), 62)

        ridge(hz - int(h * 0.025), h * 0.095, 2.4, 3.2, 7.5,
              blend(p["bg"], p["surface3"], 0.78), SS * 1.3,
              blend(p["hi"], p["surface2"], 0.35), valley_dip=0.52)
        add_mist(hz - int(h * 0.015), int(h * 0.032), 54)

        ridge(hz + int(h * 0.002), h * 0.055, 4.1, 2.6, 6.3,
              blend(p["bg"], p["surface2"], 0.60), SS * 1.0,
              blend(p["hi"], p["bg"], 0.24), valley_dip=0.48)

        # Still river basin with subtle perspective depth
        d = ImageDraw.Draw(img)
        water_top = c255(blend(p["surface3"], p["base"], 0.32))
        water_mid = c255(blend(p["surface"], p["base"], 0.16))
        water_deep = c255(blend(p["bg"], "#0c100e", 0.30))
        for y in range(hz, h):
            f = (y - hz) / (h - hz)
            if f < 0.40:
                k = (f / 0.40) ** 1.1
                col = tuple(round(a + (b - a) * k) for a, b in zip(water_top, water_mid))
            else:
                k = ((f - 0.40) / 0.60) ** 1.2
                col = tuple(round(a + (b - a) * k) for a, b in zip(water_mid, water_deep))
            d.line([(0, y), (w, y)], fill=col)

        # Soft foreground riverbanks framing left and right corners
        shore = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        shd = ImageDraw.Draw(shore)
        left_bank = [(0, hz + int(h * 0.05))]
        for x in range(0, int(w * 0.46), SS * 4):
            fx = x / (w * 0.46)
            yy = hz + int(h * (0.05 + 0.14 * (fx ** 1.5) + 0.012 * math.sin(fx * 9)))
            left_bank.append((x, yy))
        left_bank += [(0, h)]
        shd.polygon(left_bank, fill=c255(blend(p["bg"], "#0b0f0c", 0.45)) + (215,))

        right_bank = [(w, hz + int(h * 0.09))]
        for x in range(w, int(w * 0.58), -SS * 4):
            fx = (w - x) / (w * 0.42)
            yy = hz + int(h * (0.09 + 0.19 * (fx ** 1.45) + 0.010 * math.cos(fx * 8)))
            right_bank.append((x, yy))
        right_bank += [(w, h)]
        shd.polygon(right_bank, fill=c255(blend(p["bg"], "#0b0f0c", 0.45)) + (215,))
        shore = shore.filter(ImageFilter.GaussianBlur(SS * 1.4))
        img = Image.alpha_composite(img.convert("RGBA"), shore).convert("RGB")

        # Dawn light shimmer across the river surface
        refl = Image.new("RGBA", (w, h), (0, 0, 0, 0))
        rd = ImageDraw.Draw(refl)
        for i in range(30):
            f = i / 29
            yy = hz + int((h - hz) * (0.025 + 0.78 * (f ** 1.15)))
            cx = int(w * (0.66 - 0.08 * f + 0.024 * math.sin(i * 2.1)))
            half = int(w * (0.022 + 0.115 * f))
            a = int(125 * (1 - f) ** 1.5) + 10
            rd.line([(cx - half, yy), (cx + half, yy)],
                    fill=c255(blend(p["hi"], p["base"], 0.35)) + (a,),
                    width=SS * (1 if f < 0.45 else 2))
        refl = refl.filter(ImageFilter.GaussianBlur(SS * 1.2))
        img = Image.alpha_composite(img.convert("RGBA"), refl).convert("RGB")

        # Fine film grain after downsampling prevents banding
        img = img.resize((W, H), Image.LANCZOS)
        noise = Image.effect_noise((W, H), 9).convert("L")
        img = Image.blend(img, Image.merge("RGB", (noise, noise, noise)), 0.016)
        img.save(os.path.join(DIST, f"wallpapers/kaveri/contents/images/{W}x{H}.jpg"),
                 "JPEG", quality=94, subsampling=0, optimize=True)
        if W == 1366:
            thumb = img.resize((640, 360), Image.LANCZOS)
            thumb.save(os.path.join(DIST, "wallpapers/kaveri/contents/screenshot.png"),
                       "PNG", optimize=True)
    meta = {
        "KPlugin": {
            "Authors": [{"Name": "mukund-buddy"}],
            "Id": "kaveri",
            "License": "CC-BY-4.0",
            "Name": "Kaveri — Misty Gorge at Dawn",
        }
    }
    write("wallpapers/kaveri/metadata.json", json.dumps(meta, indent=4) + "\n")


# ---------------------------------------------------------------- look and feel

def build_lookandfeel(p: dict, t: dict) -> None:
    tid, name = t["id"], t["name"]
    meta = {
        "KPackageStructure": "Plasma/LookAndFeel",
        "KPlugin": {
            "Authors": [{"Name": "mukund-buddy", "Email": ""}],
            "Category": "Global Themes",
            "Description": "Kaveri — calm river-stone desktop: flat waterline panels, hairline "
                           "borders, muted celadon accent, IBM Plex type, generated dawn wallpaper.",
            "Id": tid,
            "License": "LGPL-2.1-or-later",
            "Name": name,
            "Version": "1.0.0",
            "Website": "https://github.com/mukund-buddy",
        },
        "Keywords": "kaveri;calm;green;minimal;dark;river",
        "X-Plasma-APIVersion": "2",
    }
    write("plasma/look-and-feel/kaveri/metadata.json", json.dumps(meta, indent=4) + "\n")
    defaults = f"""[kdeglobals][KDE]
widgetStyle=Breeze
AnimationDurationFactor=0.5

[kdeglobals][General]
ColorScheme={name}
font={t['fonts']['ui']},{t['fonts']['ui_size']},-1,5,400,0,0,0,0,0
fixed={t['fonts']['mono']},{t['fonts']['mono_size']},-1,5,400,0,0,0,0,0
menuFont={t['fonts']['ui']},{t['fonts']['ui_size']},-1,5,400,0,0,0,0,0
toolBarFont={t['fonts']['ui']},{t['fonts']['ui_size']},-1,5,400,0,0,0,0,0
smallestReadableFont={t['fonts']['ui']},9,-1,5,400,0,0,0,0,0

[kdeglobals][Icons]
Theme={tid}

[plasmarc][Theme]
name={tid}

[Wallpaper]
Image=kaveri

[kcminputrc][Mouse]
cursorTheme=breeze_cursors

[kwinrc][org.kde.kdecoration2]
library=org.kde.kwin.aurorae
theme=__aurorae__svg__{tid}
BorderSize=None

[kwinrc][Plugins]
blurEnabled=false
backgroundcontrastEnabled=false
contrastEnabled=false
magiclampEnabled=false
scaleEnabled=false
squashEnabled=false
zoomEnabled=false
slideEnabled=true

[ksplashrc][KSplash]
Theme=kaveri

[kwinrc][WindowSwitcher]
LayoutName=org.kde.breeze.desktop

[kwinrc][DesktopSwitcher]
LayoutName=org.kde.breeze.desktop
"""
    write("plasma/look-and-feel/kaveri/contents/defaults", defaults)

    # static splash: our own clean-room QML, no copied code
    splash = f"""import QtQuick

Rectangle {{
    id: root
    property int stage
    color: "{p['bg']}"

    Image {{
        anchors.fill: parent
        source: "images/splash.jpg"
        fillMode: Image.PreserveAspectCrop
        asynchronous: true
    }}

    Image {{
        anchors.centerIn: parent
        source: "images/mark.svg"
        width: 96
        height: 96
        asynchronous: true
    }}

    Rectangle {{
        anchors.horizontalCenter: parent.horizontalCenter
        anchors.bottom: parent.bottom
        anchors.bottomMargin: 56
        width: 140
        height: 2
        radius: 1
        color: "{p['base']}"
        opacity: 0.55
    }}
}}
"""
    write("plasma/look-and-feel/kaveri/contents/splash/Splash.qml", splash)
    write("plasma/look-and-feel/kaveri/contents/splash/images/mark.svg",
          f'<svg xmlns="http://www.w3.org/2000/svg" width="96" height="96" viewBox="0 0 64 64">\n'
          f'{icon_start(p)}\n</svg>\n')
    src = os.path.join(DIST, "wallpapers/kaveri/contents/images/1366x768.jpg")
    dst = os.path.join(DIST, "plasma/look-and-feel/kaveri/contents/splash/images/splash.jpg")
    os.makedirs(os.path.dirname(dst), exist_ok=True)
    shutil.copyfile(src, dst)

    build_preview(p, t)


def build_preview(p: dict, t: dict) -> None:
    from PIL import Image, ImageDraw

    w, h = 640, 360
    src = Image.open(os.path.join(DIST, "wallpapers/kaveri/contents/images/1366x768.jpg")).convert("RGB")
    img = src.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    # top floating bar
    d.rounded_rectangle([12, 6, w - 12, 22], radius=6, fill=p["surface"], outline=p["border"])
    d.ellipse([20, 10, 28, 18], fill=p["base"])
    d.rounded_rectangle([w // 2 - 28, 11, w // 2 + 28, 17], radius=3, fill=p["text"])
    # bottom centered floating dock
    d.rounded_rectangle([w // 2 - 90, h - 30, w // 2 + 90, h - 6], radius=8, fill=p["surface"], outline=p["border"])
    d.line([w // 2 - 84, h - 30, w // 2 + 84, h - 30], fill=p["hi"])
    for idx in range(5):
        ix = w // 2 - 68 + idx * 34
        d.rounded_rectangle([ix - 7, h - 25, ix + 7, h - 11], radius=3, fill=p["base"] if idx == 0 else p["surface3"])
    # home screen cards
    d.rounded_rectangle([34, 48, 220, 148], radius=8, fill=p["surface"], outline=p["border"])
    d.line([42, 48, 212, 48], fill=p["hi"])
    d.rounded_rectangle([50, 66, 130, 88], radius=3, fill=p["text"])
    d.rounded_rectangle([34, 162, 220, 240], radius=8, fill=p["surface"], outline=p["border"])
    # window
    x0, y0, x1, y1 = 248, 62, 598, 276
    d.rounded_rectangle([x0, y0, x1, y1], radius=8, fill=p["surface"], outline=p["border_hi"])
    d.rectangle([x0 + 1, y0 + 2, x1 - 1, y0 + 28], fill=p["surface2"])
    d.rectangle([x0 + 1, y0 + 1, x1 - 1, y0 + 2], fill=p["hi"])
    for i, cx in enumerate((x1 - 56, x1 - 36, x1 - 16)):
        d.ellipse([cx - 6, y0 + 9, cx + 6, y0 + 21],
                  fill=p["error"] if i == 2 else p["surface3"])
    d.rounded_rectangle([x0 + 18, y0 + 44, x0 + 130, y0 + 47], radius=1, fill=p["text"])
    d.rounded_rectangle([x0 + 18, y0 + 60, x0 + 260, y0 + 63], radius=1, fill=p["secondary"])
    d.rounded_rectangle([x0 + 18, y0 + 76, x0 + 220, y0 + 79], radius=1, fill=p["border_hi"])
    os.makedirs(os.path.join(DIST, "plasma/look-and-feel/kaveri/contents/previews"), exist_ok=True)
    img.save(os.path.join(DIST, "plasma/look-and-feel/kaveri/contents/previews/preview.png"), "PNG", optimize=True)
    img.save(os.path.join(DIST, "plasma/look-and-feel/kaveri/contents/previews/lockscreen.png"), "PNG", optimize=True)


def build_plasmoids() -> None:
    """Copy custom Kaveri Plasma 6 widgets and layout script into dist/."""
    src_root = os.path.join(HERE, "plasmoids")
    if os.path.isdir(src_root):
        dst_root = os.path.join(DIST, "plasma/plasmoids")
        os.makedirs(dst_root, exist_ok=True)
        for name in sorted(os.listdir(src_root)):
            src = os.path.join(src_root, name)
            if os.path.isdir(src):
                shutil.copytree(src, os.path.join(dst_root, name), dirs_exist_ok=True)

    layout_src = os.path.join(HERE, "layout")
    if os.path.isdir(layout_src):
        shutil.copytree(layout_src, os.path.join(DIST, "layout"), dirs_exist_ok=True)


# ---------------------------------------------------------------- docs / manifest

def build_manifest() -> int:
    files = []
    for base, _, fs in os.walk(DIST):
        for f in fs:
            files.append(os.path.relpath(os.path.join(base, f), DIST))
    files.sort()
    write("BUILD-MANIFEST.txt", "\n".join(files) + "\n")
    return len(files)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="contrast audit only")
    args = ap.parse_args()

    t = json.load(open(os.path.join(HERE, "tokens.json"), encoding="utf-8"))
    p = palette(t)
    ansi = ansi_palette()
    print("Contrast audit:")
    fails = check(p, ansi)
    if fails:
        print("\nBUILD FAILED — contrast bands violated:")
        for f in fails:
            print("  " + f)
        return 1
    print("\nPalette:")
    for k in ("bg", "surface", "surface2", "surface3", "border", "border_hi",
              "text", "secondary", "base", "hi", "selection", "ok", "warn", "error"):
        print(f"  {k:11s} {p[k]}")
    if args.check:
        return 0

    if os.path.isdir(DIST):
        shutil.rmtree(DIST)
    os.makedirs(DIST)

    build_colors(p, t)
    build_plasma(p, t)
    build_aurorae(p, t)
    build_icons(p)
    build_konsole(p, t, ansi)
    build_gtk(p, t)
    build_wallpaper(p, t)
    build_lookandfeel(p, t)
    build_shell(p, t)
    build_plasmoids()

    count = build_manifest()
    print(f"\nBuilt {count} files into {DIST}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
