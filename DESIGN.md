# Kaveri — design notes

## 1. Concept

**Kaveri — river stone at dawn.**
Cool green-grey neutrals, a muted celadon accent, hairline borders and one quiet
light-line. The reference is a pebble bank at first light: the surfaces are dark and
slightly wet, the accent is the colour of shallow water over stone, and there is no
glare anywhere.

Three adjectives: **calm, grounded, legible.**

### Candidate concepts and scores

Scored 1–5 on originality, calmness, legibility on a low-res panel, cheapness to
render, and coherence across apps.

| Concept | Metaphor | Orig. | Calm | Legible | Cheap | Coherent | Total |
|---|---|---:|---:|---:|---:|---:|---:|
| **Kaveri** | river stone at dawn | 5 | 5 | 5 | 5 | 5 | **25** |
| Mosslight | moss after rain | 4 | 4 | 4 | 5 | 4 | 21 |
| Stillwater | a dark lake before sunrise | 3 | 5 | 4 | 5 | 4 | 21 |

Kaveri won because the same three motifs work at 16 px and at 1920 px: a 1 px
waterline, two-tone folders, and a muted selection. Mosslight had less contrast
between states; Stillwater was distinctive but too close to existing "deep dark"
themes.

## 2. Palette

Derived in OKLCH with a neutral hue of 158° (faint green) and an accent hue of 168°.
Neutrals are not pure grey; no `#000` or `#fff` is used.

| Token | Hex | Role |
|---|---|---|
| `bg` | `#171c19` | window/terminal background |
| `surface` | `#1e2320` | panel, dialogs, base surface |
| `surface2` | `#252a27` | raised rows, titlebar |
| `surface3` | `#2c322e` | inputs, inactive controls |
| `border` | `#363c38` | hairline borders |
| `border_hi` | `#494f4b` | stronger border / icon stone |
| `text` | `#c5cdc8` | body text |
| `secondary` | `#939a96` | secondary text |
| `base` | `#56957d` | accent (celadon) |
| `hi` | `#90bdaa` | focus / waterline |
| `selection` | `#2f453c` | selected row |
| `ok` | `#739f7c` | success (desaturated) |
| `warn` | `#c79d59` | warning |
| `error` | `#b25f56` | error (red, errors only) |
| `info` | `#7b9eb3` | information |

Contrast bands (full output in `docs/contrast-audit.txt`):

- body text 8.07–10.64:1 on the four surfaces (contract 7–11:1)
- secondary 5.55–6.00:1; disabled 4.05:1; focus ring 8.26:1
- accent link 4.55:1; on-accent text 5.51:1; selection text 7.67:1
- all 16 ANSI colours ≥ 4.87:1 against the terminal background
- semantic colours stay distinguishable without relying on colour alone (icons and
  labels accompany them)

## 3. Signature motifs

1. **Waterline.** A 1 px celadon line sits on the top edge of the panel, dialogs,
   tooltips and window titlebars. It is the same idea in the Plasma SVG frame, the
   Aurorae decoration, and the wallpaper's far bank.
2. **Two-tone folders.** Folder tab in celadon, body in a darker green-grey, with a
   fine highlight along the fold. The file-manager folder carries a magnifier; the
   generic folder carries two soft river strokes.
3. **Muted selection.** Selection is `#2f453c` — visible, never neon. Hover and
   focus are separate: hover is a slightly lighter surface, focus is the 1 px
   `hi` ring. No glows or gradients on controls.

## 4. Shape, spacing, type

- Radii: **6 px** controls, **10 px** panel, **12 px** dialogs.
- Spacing: 8 px grid.
- Borders: 1 px at low alpha; no bevels, no shadows heavier than stock Breeze.
- UI: **IBM Plex Sans 10 pt**; fixed: **IBM Plex Mono 10 pt**.
- Icons: one stroke weight, 1.5 px at 64 viewBox, two tones max, rendered at
  16/22/24/32/48/64/96/128/256 + scalable.

## 5. Reuse and what was drawn

- **Breeze Plasma theme** is the structural base: the SVG tree (9-slice frames,
  masks, `currentColor`) is copied and recoloured by `build.py`. A
  `.Kaveri-Waterline` CSS class is injected into the panel, tooltip and frame SVGs
  to make the 1 px line a token rather than a magic colour.
- **Aurorae** structure is reused; the decoration SVG is regenerated with Kaveri
  colours, button glyphs and the waterline.
- **Breeze cursors** are reused unchanged (`breeze_cursors`, 24 px).
- **68 signature icon names** are generated from a compact set of hand-drawn motifs
  (folders, home, Dolphin, Konsole, Kate, settings, store, archive, video, audio,
  images, trash, file types, status). The rest inherit Breeze.
- **Wallpaper** is generated with Pillow: a 2× supersampled dawn sky, one soft sun,
  two ridges, still water, reflection strokes, and post-resize grain. JPEG at
  quality 94, no PNG banding.

## 6. Surfaces

| Surface | How it follows Kaveri |
|---|---|
| Panel / tray / popups / notifications | Plasma style + Kaveri colour scheme; floating 38 px panel |
| Window titlebar / buttons | Aurorae `__aurorae__svg__kaveri`; same in all KDE apps |
| Dolphin | scheme, icons, IBM Plex Sans; compact places panel |
| Konsole | `Kaveri.profile` + `.colorscheme`; ANSI-16 audited |
| Kate | KDE scheme + IBM Plex Mono; no separate syntax theme |
| System Settings | scheme + icons; 76 kcm icons, 0 missing |
| GTK 3/4 | `gtk.css`, `settings.ini`; installed, not visually tested |
| Lock screen | L&F package background/preview; not locked during tests |
| SDDM | skipped (sudo not available) |

## 7. Deliberate choices

- **No pure black/white**, no neon, no glassmorphism, no large saturated surfaces.
- **One accent.** Celadon appears on selection, focus, the waterline, links and the
  wallpaper's sun/reflection — roughly 5–10% of pixels.
- **Stock behaviour.** Dolphin click mode, shortcuts, window rules and compositor
  settings are untouched.
- **Stock cursor.** Breeze cursors are legible and already match the shape language;
  a custom cursor would add risk without improving the concept.
- **JPEG wallpaper.** A 256-colour PNG showed visible banding in the sky; the
  dithered JPEG keeps the gradient smooth under 110 KB at 1920×1080.
