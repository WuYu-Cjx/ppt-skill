<div align="center">

<img src="assets/logo.png" width="128" alt="ppt-skill logo" />

# SEAM · Presentation Skill

**One `deck.json`, two deliverables: a single-file HTML deck and a native PPTX.**

[![Version](https://img.shields.io/badge/version-1.4.0-0B0B0C?style=flat-square)](SKILL.md)
[![License](https://img.shields.io/badge/license-MIT-0B0B0C?style=flat-square)](LICENSE)
[![Size](https://img.shields.io/badge/package-%3C%203%20MB-0B0B0C?style=flat-square)](scripts/check_size.py)
[![Python](https://img.shields.io/badge/python-3.9%2B-0B0B0C?style=flat-square)](https://www.python.org/)

[简体中文](README.md) · [English](README.en.md) · [繁體中文](README.zh-TW.md)

</div>

---

An original monochrome presentation theme with two zero-dependency builders. Every page uses only black, white and grey — no decorative graphics or colour blocks. Hierarchy comes from type size, weight, whitespace and hairline rules alone. No external fonts, icons, templates, code snippets or network requests.

- **Restrained page turns**: HTML and PPTX both turn pages normally. Elements with the same role slide from their old position to their new one; everything else fades in place. No camera zooms, no scaling, no staggered entrances.
- **Complete layout set**: 13 layouts cover cover, contents, section, statement, points, metrics, compare, split, image plate, quote, table, timeline and closing.
- **Rules for images**: photos only go on the `image` plate page — cropped to a fixed ratio, desaturated to greyscale, 12px paper margin plus a 1px hairline frame, identical in both outputs.
- **Identical on both ends**: one `deck.json` builds HTML and PPTX from the same tokens (1600×900 px ↔ 13.333×7.5 in).

## Install

Drop the whole `ppt-skill/` folder into your skills directory:

- Windows: `C:\Users\<you>\.workbuddy\skills\ppt-skill\`
- macOS / Linux: `~/.workbuddy/skills/ppt-skill/`

Only Python 3.9+ standard library is required — no `pip install`, no Node, no browser extension. `prep_image.py` (crop, desaturate, compress) is optional and needs Pillow; builds work without it.

## Quick start

```bash
cd ppt-skill
cp templates/starter.json out/my-deck.json        # replace with your content
python scripts/validate_deck.py -i out/my-deck.json
python scripts/build_html.py -i out/my-deck.json -o out/my-deck.html
python scripts/build_pptx.py -i out/my-deck.json -o out/my-deck.pptx
```

Once installed, just ask the assistant for "a deck about …". It asks whether you want HTML or PPTX first, then writes, validates and builds.

## Commands

| Command | What it does |
| --- | --- |
| `python scripts/validate_deck.py -i deck.json` | Validate only; `--json` echoes the parsed structure |
| `python scripts/build_html.py -i deck.json -o deck.html` | Single-file HTML; `--theme <id>` switches theme |
| `python scripts/build_pptx.py -i deck.json -o deck.pptx` | PPTX; `--theme`, `--transition-ms 0` disables transitions |
| `python scripts/prep_image.py -i raw.jpg -o plate.jpg --ratio 3:2 --focus center --width 1600` | Optional: crop to ratio, greyscale, resize to 1600px, strip EXIF, save JPEG |
| `python scripts/check_size.py [--zip out/ppt-skill.zip]` | Measure zipped / unzipped size and package; exits 2 over 3MB |
| `python scripts/pack_market.py` | Build both store packages at once: WorkBuddy (`ppt-skill.zip`) and SkillHub (`ppt-skill-skillhub.zip`) |

## Deliverables

**HTML** — one file, about 50–70KB for 10–14 text pages (each image plate adds roughly 1/3 of the source file as base64). Double-click to open, scales to any window. Keyboard, wheel, touch, fullscreen and a progress HUD all work. Query parameters: `?slide=7` or `#7` jumps to page 7, `?still=1` static mode, `?motion=off` disables animation but keeps navigation.

**PPTX** — every page is native shapes; only `image` plates embed local pictures (`ppt/media/`, cropped with `a:srcRect`, greyscaled with `a:grayscl`). Transitions use native `p159:morph option="byObject"` (700ms); shapes are prefixed `!!` so same-named objects morph between adjacent slides, with a fade fallback for older readers. Text and pictures stay editable in PowerPoint.

## Templates and examples

| File | Description |
| --- | --- |
| `templates/showcase.json` | 15-page theme whitepaper covering all 13 layouts (includes one original greyscale plate) |
| `templates/starter.json` | 10-page starting template with a centred cover |
| `templates/assets/plate-light.jpg` | Procedurally generated original greyscale sample (~19KB) |
| `examples/minimal.json` | Minimal 6-page example |
| `examples/minimal.html` / `.pptx` | Built outputs of the example, ready to open |

## Layout

```
ppt-skill/
├── SKILL.md                 skill instructions and workflow (assistant entry)
├── README.md  README.en.md  README.zh-TW.md
├── LICENSE  .gitignore
├── assets/logo.png          skill icon
├── scripts/                 validator, builders, OOXML writer, image prep, size check, market packer
├── themes/mono-seam/        theme package: theme.json / theme.css / deck.js
├── templates/               showcase.json / starter.json / assets/
├── examples/                minimal.json and outputs
└── references/              schema, content guide, theme spec, design principles, QA checklist
```

## Constraints

- **Size**: the whole folder stays under 3MB zipped and unzipped; `__pycache__`, `qa/` and `dist/` never enter the archive.
- **Original work**: theme, code, graphics, template copy and sample plates are original; no third-party fonts, icons, templates or code are bundled or referenced. Design follows generic interface principles only (hierarchy, whitespace, contrast, consistency, legibility, optional motion, keyboard access).
- **Compatibility**: HTML needs a recent Chrome / Edge / Safari / Firefox; PPTX Morph transitions need PowerPoint 2019/365 or a current WPS build — older readers show static slides.

## License

Code, theme and docs are released under the [MIT License](LICENSE): use, modify and redistribute freely, keep the copyright and license notice.

**Name and brand**: "隙光", "SEAM" and "mono-seam" identify this theme. MIT does not grant trademark rights; if you fork or redistribute a modified version, rename it rather than presenting it as the original theme.

<div align="center">

**[⬆ Back to top](#)**

</div>
