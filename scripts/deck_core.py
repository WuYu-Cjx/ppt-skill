#!/usr/bin/env python3
"""Shared loading, normalisation and validation for the SEAM deck builder."""
from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
THEMES_DIR = ROOT / "themes"

DEFAULT_TONE = {
    "cover": "dark",
    "toc": "light",
    "section": "dark",
    "statement": "light",
    "points": "light",
    "metrics": "dark",
    "compare": "light",
    "split": "light",
    "image": "light",
    "quote": "dark",
    "table": "light",
    "timeline": "light",
    "closing": "dark",
}

LAYOUTS = tuple(DEFAULT_TONE.keys())

TONE_VALUES = {"light", "dark"}

# Image plate geometry shared by both builders (px on the 1600 x 900 canvas).
PLATE_TOP = 140.0
PLATE_HEIGHT = 592.0
PLATE_LEFT = 104.0
PLATE_WIDTH_MAX = 1392.0
PLATE_MAT = 12.0        # paper mat between the photo and the hairline frame
PLATE_BORDER = 1.0      # hairline frame width
PLATE_CAPTION_GAP = 20.0
PLATE_CAPTION_TOP = PLATE_TOP + PLATE_HEIGHT + PLATE_CAPTION_GAP

IMAGE_RATIOS = {
    "21:9": 21 / 9,
    "16:9": 16 / 9,
    "3:2": 3 / 2,
    "4:3": 4 / 3,
    "1:1": 1.0,
    "4:5": 4 / 5,
    "3:4": 3 / 4,
    "2:3": 2 / 3,
}
IMAGE_FOCUS = ("center", "top", "bottom", "left", "right")
IMAGE_MAX_BYTES = 600 * 1024
IMAGE_TOTAL_MAX_BYTES = 4 * 1024 * 1024
IMAGE_MIN_EDGE = 600


class DeckError(ValueError):
    """A content or theme problem that should stop the build with a clear message."""


def load_json(path: Path) -> dict:
    try:
        text = path.read_text(encoding="utf-8")
    except OSError as exc:
        raise DeckError(f"无法读取文件：{path}（{exc}）") from exc
    try:
        data = json.loads(text)
    except json.JSONDecodeError as exc:
        raise DeckError(f"JSON 格式错误：{path} 第 {exc.lineno} 行第 {exc.colno} 列：{exc.msg}") from exc
    if not isinstance(data, dict):
        raise DeckError(f"{path} 顶层必须是一个 JSON 对象。")
    return data


def load_theme(theme_id: str) -> dict:
    theme_dir = THEMES_DIR / theme_id
    theme_file = theme_dir / "theme.json"
    if not theme_file.exists():
        raise DeckError(f"找不到主题：{theme_id}。可用主题见 themes/ 目录。")
    theme = load_json(theme_file)
    theme["_dir"] = str(theme_dir)
    theme["_css"] = (theme_dir / "theme.css").read_text(encoding="utf-8")
    theme["_js"] = (theme_dir / "deck.js").read_text(encoding="utf-8")
    return theme


def load_deck(path: Path, theme_override: str | None = None) -> tuple[dict, dict]:
    deck = load_json(path)
    theme_id = theme_override or (deck.get("theme") if isinstance(deck.get("theme"), str) else "mono-seam")
    if isinstance(deck.get("theme"), dict):
        theme_id = theme_override or deck["theme"].get("id", "mono-seam")
    theme = load_theme(theme_id)
    errors = validate_deck(deck, theme, base_dir=Path(path).resolve().parent)
    if errors:
        joined = "\n".join(f"  - {e}" for e in errors)
        raise DeckError(f"内容校验未通过（{len(errors)} 项）：\n{joined}")
    return deck, theme


# -- images ------------------------------------------------------------------

class ImageError(ValueError):
    """Unreadable or unsupported image file."""


def image_info(data: bytes) -> dict:
    """Read intrinsic size and EXIF orientation from PNG / JPEG bytes (stdlib only)."""
    if data.startswith(b"\x89PNG\r\n\x1a\n") and len(data) >= 24 and data[12:16] == b"IHDR":
        width = int.from_bytes(data[16:20], "big")
        height = int.from_bytes(data[20:24], "big")
        if width and height:
            return {"format": "png", "ext": "png", "width": width, "height": height, "orientation": 1}
    if data.startswith(b"\xff\xd8"):
        return _jpeg_info(data)
    raise ImageError("只支持 JPEG 或 PNG 图片。")


def _jpeg_info(data: bytes) -> dict:
    i, n = 2, len(data)
    width = height = 0
    orientation = 1
    while i + 4 <= n:
        if data[i] != 0xFF:
            i += 1
            continue
        while i < n and data[i] == 0xFF:
            i += 1
        if i >= n:
            break
        marker = data[i]
        i += 1
        if marker in (0xD8, 0x01) or 0xD0 <= marker <= 0xD7:
            continue
        if marker == 0xD9 or marker == 0xDA:
            break  # EOI / start of scan
        if i + 2 > n:
            break
        seg_len = int.from_bytes(data[i:i + 2], "big")
        if seg_len < 2 or i + seg_len > n:
            break
        seg = data[i + 2:i + seg_len]
        if marker == 0xE1 and seg.startswith(b"Exif\x00\x00"):
            found = _exif_orientation(seg[6:])
            if found:
                orientation = found
        elif marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7, 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
            if len(seg) >= 5:
                height = int.from_bytes(seg[1:3], "big")
                width = int.from_bytes(seg[3:5], "big")
        i += seg_len
    if not width or not height:
        raise ImageError("无法读取 JPEG 尺寸，请重新导出该图片。")
    return {"format": "jpeg", "ext": "jpeg", "width": width, "height": height, "orientation": orientation}


def _exif_orientation(tiff: bytes) -> int:
    if len(tiff) < 8:
        return 0
    order = "little" if tiff[:2] == b"II" else ("big" if tiff[:2] == b"MM" else "")
    if not order or int.from_bytes(tiff[2:4], order) != 42:
        return 0
    offset = int.from_bytes(tiff[4:8], order)
    if offset + 2 > len(tiff):
        return 0
    count = int.from_bytes(tiff[offset:offset + 2], order)
    p = offset + 2
    for _ in range(count):
        if p + 12 > len(tiff):
            break
        tag = int.from_bytes(tiff[p:p + 2], order)
        typ = int.from_bytes(tiff[p + 2:p + 4], order)
        cnt = int.from_bytes(tiff[p + 4:p + 8], order)
        if tag == 0x0112 and typ == 3 and cnt >= 1:
            return int.from_bytes(tiff[p + 8:p + 10], order)
        p += 12
    return 0


def resolve_image(base_dir: Path, src: str) -> Path:
    path = Path(src)
    return path if path.is_absolute() else Path(base_dir) / path


def cover_crop(src_w: int, src_h: int, box_w: float, box_h: float,
               focus: str = "center") -> tuple[float, float, float, float]:
    """Crop fractions (left, top, right, bottom) so the photo covers the box undistorted."""
    if src_w <= 0 or src_h <= 0 or box_w <= 0 or box_h <= 0:
        return 0.0, 0.0, 0.0, 0.0
    src_ratio = src_w / src_h
    box_ratio = box_w / box_h
    l = t = r = b = 0.0
    if src_ratio > box_ratio:
        cut = 1.0 - box_ratio / src_ratio
        if focus == "left":
            r = cut
        elif focus == "right":
            l = cut
        else:
            l = r = cut / 2
    elif src_ratio < box_ratio:
        cut = 1.0 - src_ratio / box_ratio
        if focus == "top":
            b = cut
        elif focus == "bottom":
            t = cut
        else:
            t = b = cut / 2
    return l, t, r, b


def clean_text(value) -> str:
    if value is None:
        return ""
    s = str(value).replace("\r\n", "\n").replace("\r", "\n")
    s = "".join(ch for ch in s if ch == "\n" or ch == "\t" or unicodedata.category(ch)[0] != "C")
    return s.strip()


def one_line(value) -> str:
    return re.sub(r"\s+", " ", clean_text(value)).strip()


def weighted_len(value) -> float:
    """Approximate optical width in em units: CJK = 1, Latin/digits = 0.56."""
    s = clean_text(value).replace("\n", "")
    total = 0.0
    for ch in s:
        if ch.isspace():
            total += 0.3
        elif ord(ch) > 0x2E7F:
            total += 1.0
        elif ch.isupper():
            total += 0.64
        else:
            total += 0.54
    return total


def esc(value) -> str:
    s = clean_text(value)
    return (s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
             .replace('"', "&quot;"))


def br(value) -> str:
    return esc(value).replace("\n", "<br>")


def slide_tone(slide: dict) -> str:
    tone = slide.get("tone") or DEFAULT_TONE.get(slide.get("type", ""), "light")
    return tone if tone in TONE_VALUES else DEFAULT_TONE.get(slide.get("type", ""), "light")


def slide_aria_title(slide: dict) -> str:
    kind = slide.get("type")
    if kind == "quote":
        return one_line(slide.get("quote", ""))[:26]
    if kind == "statement":
        return one_line(slide.get("text", ""))[:26]
    if kind == "toc":
        return one_line(slide.get("title") or "目录")
    if kind == "image":
        img = slide.get("image")
        if isinstance(img, dict):
            cap = one_line(img.get("caption") or img.get("alt") or "")
            if cap:
                return cap[:26]
        return one_line(slide.get("eyebrow") or "图版")
    if kind == "closing":
        return one_line(slide.get("title", ""))
    return one_line(slide.get("title", ""))


def footer_left(slide: dict, deck: dict) -> str:
    meta = deck.get("meta", {})
    for key in ("source", "label", "eyebrow"):
        val = slide.get(key)
        if val:
            return one_line(val)
    if meta.get("footer"):
        return one_line(meta["footer"])
    return one_line(meta.get("title", ""))


def fmt_number(value) -> str:
    if isinstance(value, bool):
        return str(value)
    if isinstance(value, int):
        return f"{value:,}"
    if isinstance(value, float):
        if abs(value - round(value)) < 1e-9:
            return f"{int(round(value)):,}"
        return f"{value:,.1f}".rstrip("0").rstrip(".")
    return str(value)


def _is_num(v) -> bool:
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def _check_text(errors: list[str], where: str, value, *, required=False, max_len=None, allow_empty=False):
    if value is None:
        if required:
            errors.append(f"{where} 缺失。")
        return
    if not isinstance(value, str):
        errors.append(f"{where} 必须是文本。")
        return
    s = clean_text(value)
    if not s and required and not allow_empty:
        errors.append(f"{where} 不能为空。")
    if max_len is not None and weighted_len(s) > max_len:
        errors.append(f"{where} 过长（建议不超过 {max_len} 个全角字宽，当前约 {weighted_len(s):.1f}）。")


def validate_deck(deck: dict, theme: dict, base_dir: Path | None = None) -> list[str]:
    errors: list[str] = []
    image_total = [0, False]  # [bytes seen, over-budget already reported]
    meta = deck.get("meta")
    if not isinstance(meta, dict):
        errors.append("meta 必须是对象，至少包含 title。")
        meta = {}
    _check_text(errors, "meta.title", meta.get("title"), required=True, max_len=36)
    _check_text(errors, "meta.footer", meta.get("footer"), max_len=46)
    slides = deck.get("slides")
    if not isinstance(slides, list) or not slides:
        errors.append("slides 必须是非空数组。")
        return errors
    if len(slides) > 60:
        errors.append("幻灯片数量请控制在 60 页以内（HTML 体积与导航体验考虑）。")

    for idx, s in enumerate(slides, start=1):
        tag = f"第 {idx} 页"
        if not isinstance(s, dict):
            errors.append(f"{tag} 必须是对象。")
            continue
        kind = s.get("type")
        if kind not in LAYOUTS:
            errors.append(f"{tag} 的 type「{kind}」不受支持；可用：{', '.join(LAYOUTS)}。")
            continue
        if "tone" in s and s["tone"] not in TONE_VALUES:
            errors.append(f"{tag} 的 tone 只能是 light 或 dark。")

        if kind == "cover":
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=17)
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=34)
            _check_text(errors, f"{tag} latin", s.get("latin"), max_len=38)
            _check_text(errors, f"{tag} subtitle", s.get("subtitle"), max_len=52)
            if s.get("align", "left") not in ("left", "center"):
                errors.append(f"{tag} 的 align 只能是 left 或 center。")
            _validate_meta(errors, f"{tag} meta", s.get("meta"))
        elif kind == "toc":
            _check_text(errors, f"{tag} title", s.get("title") or "目录", required=True, max_len=6)
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=30)
            _check_text(errors, f"{tag} lead", s.get("lead"), max_len=42)
            items = s.get("items")
            if not isinstance(items, list) or not (2 <= len(items) <= 6):
                errors.append(f"{tag} items 必须是 2–6 项。")
            else:
                for j, it in enumerate(items, start=1):
                    if not isinstance(it, dict):
                        errors.append(f"{tag} items[{j}] 必须是对象。")
                        continue
                    _check_text(errors, f"{tag} items[{j}].no", it.get("no"), required=True, max_len=2)
                    _check_text(errors, f"{tag} items[{j}].title", it.get("title"), required=True, max_len=12)
                    _check_text(errors, f"{tag} items[{j}].desc", it.get("desc"), max_len=26)
                    _check_text(errors, f"{tag} items[{j}].page", it.get("page"), required=True, max_len=7)
        elif kind == "section":
            _check_text(errors, f"{tag} no", s.get("no"), required=True, max_len=2)
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=32)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=17)
            _check_text(errors, f"{tag} body", s.get("body"), max_len=48)
        elif kind == "statement":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} text", s.get("text"), required=True, max_len=54)
            _check_text(errors, f"{tag} support", s.get("support"), max_len=58)
            _check_text(errors, f"{tag} note", s.get("note"), max_len=22)
        elif kind == "points":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=20)
            _check_text(errors, f"{tag} lead", s.get("lead"), max_len=38)
            items = s.get("items")
            if not isinstance(items, list) or not (2 <= len(items) <= 4):
                errors.append(f"{tag} items 必须是 2–4 项。")
            else:
                if s.get("lead") and weighted_len(s.get("title", "")) > 13:
                    errors.append(f"{tag} 有 lead 时 title 建议不超过 13 个全角字宽，否则会与右上角说明相撞。")
                for j, it in enumerate(items, start=1):
                    if not isinstance(it, dict):
                        errors.append(f"{tag} items[{j}] 必须是对象。")
                        continue
                    _check_text(errors, f"{tag} items[{j}].title", it.get("title"), required=True, max_len=12)
                    _check_text(errors, f"{tag} items[{j}].body", it.get("body"), required=True, max_len=64)
                    _check_text(errors, f"{tag} items[{j}].no", it.get("no"), max_len=2)
        elif kind == "metrics":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=18)
            metrics = s.get("metrics")
            if not isinstance(metrics, list) or not (2 <= len(metrics) <= 3):
                errors.append(f"{tag} metrics 必须是 2–3 项。")
            else:
                for j, m in enumerate(metrics, start=1):
                    if not isinstance(m, dict):
                        errors.append(f"{tag} metrics[{j}] 必须是对象。")
                        continue
                    _check_text(errors, f"{tag} metrics[{j}].value", m.get("value"), required=True, max_len=8)
                    _check_text(errors, f"{tag} metrics[{j}].label", m.get("label"), required=True, max_len=16)
                    _check_text(errors, f"{tag} metrics[{j}].note", m.get("note"), max_len=20)
            chart = s.get("chart")
            if not isinstance(chart, dict):
                errors.append(f"{tag} chart 必须是对象。")
            else:
                _check_text(errors, f"{tag} chart.title", chart.get("title"), required=True, max_len=26)
                _check_text(errors, f"{tag} chart.unit", chart.get("unit"), max_len=20)
                bars = chart.get("bars")
                if not isinstance(bars, list) or not (2 <= len(bars) <= 5):
                    errors.append(f"{tag} chart.bars 必须是 2–5 项。")
                else:
                    for j, b in enumerate(bars, start=1):
                        if not isinstance(b, dict):
                            errors.append(f"{tag} chart.bars[{j}] 必须是对象。")
                            continue
                        _check_text(errors, f"{tag} chart.bars[{j}].label", b.get("label"), required=True, max_len=12)
                        if not _is_num(b.get("value")):
                            errors.append(f"{tag} chart.bars[{j}].value 必须是数字。")
                        elif b["value"] < 0:
                            errors.append(f"{tag} chart.bars[{j}].value 不能为负数。")
                    max_v = chart.get("max")
                    if max_v is not None and (not _is_num(max_v) or max_v <= 0):
                        errors.append(f"{tag} chart.max 必须是正数。")
                    elif _is_num(max_v):
                        for j, b in enumerate(bars, start=1):
                            if isinstance(b, dict) and _is_num(b.get("value")) and b["value"] > max_v:
                                errors.append(f"{tag} chart.bars[{j}].value 超过 chart.max（{max_v}）。")
                _check_text(errors, f"{tag} chart.foot", chart.get("foot"), max_len=30)
        elif kind == "compare":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=17)
            for side in ("left", "right"):
                block = s.get(side)
                if not isinstance(block, dict):
                    errors.append(f"{tag} {side} 必须是对象。")
                    continue
                _check_text(errors, f"{tag} {side}.kicker", block.get("kicker"), required=True, max_len=20)
                _check_text(errors, f"{tag} {side}.title", block.get("title"), required=True, max_len=14)
                pts = block.get("points")
                if not isinstance(pts, list) or not (2 <= len(pts) <= 4):
                    errors.append(f"{tag} {side}.points 必须是 2–4 项。")
                else:
                    for j, p in enumerate(pts, start=1):
                        _check_text(errors, f"{tag} {side}.points[{j}]", p, required=True, max_len=30)
        elif kind == "split":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=14)
            _check_text(errors, f"{tag} body", s.get("body"), max_len=76)
            pts = s.get("points", [])
            if pts is None:
                pts = []
            if not isinstance(pts, list) or len(pts) > 3:
                errors.append(f"{tag} points 必须是最多 3 项的数组。")
            else:
                for j, p in enumerate(pts, start=1):
                    _check_text(errors, f"{tag} points[{j}]", p, required=True, max_len=18)
        elif kind == "image":
            _validate_image_block(errors, tag, s, base_dir, image_total)
        elif kind == "quote":
            _check_text(errors, f"{tag} quote", s.get("quote"), required=True, max_len=58)
            _check_text(errors, f"{tag} source", s.get("source"), max_len=40)
        elif kind == "table":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=20)
            _check_text(errors, f"{tag} note", s.get("note"), max_len=64)
            headers = s.get("headers")
            rows = s.get("rows")
            if not isinstance(headers, list) or not (2 <= len(headers) <= 4):
                errors.append(f"{tag} headers 必须是 2–4 列。")
                headers = None
            else:
                for j, h in enumerate(headers, start=1):
                    _check_text(errors, f"{tag} headers[{j}]", h, required=True, max_len=10)
            if not isinstance(rows, list) or not (1 <= len(rows) <= 6):
                errors.append(f"{tag} rows 必须是 1–6 行。")
            else:
                for r_i, row in enumerate(rows, start=1):
                    if not isinstance(row, list) or (headers is not None and len(row) != len(headers)):
                        errors.append(f"{tag} rows[{r_i}] 的列数必须与 headers 一致。")
                        continue
                    for c_i, cell in enumerate(row, start=1):
                        _check_text(errors, f"{tag} rows[{r_i}][{c_i}]", cell, required=True, max_len=24)
            widths = s.get("widths")
            if widths is not None:
                if not isinstance(widths, list) or (headers is not None and len(widths) != len(headers)):
                    errors.append(f"{tag} widths 的列数必须与 headers 一致。")
                elif not all(_is_num(w) and w > 0 for w in widths) or abs(sum(widths) - 1.0) > 0.02:
                    errors.append(f"{tag} widths 必须为正数且总和为 1（例如 [0.2, 0.36, 0.44]）。")
        elif kind == "timeline":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=18)
            steps = s.get("steps")
            if not isinstance(steps, list) or not (3 <= len(steps) <= 4):
                errors.append(f"{tag} steps 必须是 3–4 项。")
            else:
                for j, st in enumerate(steps, start=1):
                    if not isinstance(st, dict):
                        errors.append(f"{tag} steps[{j}] 必须是对象。")
                        continue
                    _check_text(errors, f"{tag} steps[{j}].no", st.get("no"), required=True, max_len=2)
                    _check_text(errors, f"{tag} steps[{j}].title", st.get("title"), required=True, max_len=9)
                    _check_text(errors, f"{tag} steps[{j}].body", st.get("body"), required=True, max_len=36)
        elif kind == "closing":
            _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=34)
            _check_text(errors, f"{tag} title", s.get("title"), required=True, max_len=15)
            _check_text(errors, f"{tag} subtitle", s.get("subtitle"), max_len=48)
            _check_text(errors, f"{tag} latin", s.get("latin"), max_len=36)
            _validate_meta(errors, f"{tag} meta", s.get("meta"))

        if kind not in ("cover", "closing") and s.get("source"):
            _check_text(errors, f"{tag} source", s.get("source"), max_len=56)

    return errors


def _validate_image_block(errors: list[str], tag: str, s: dict, base_dir: Path | None, total: list) -> None:
    _check_text(errors, f"{tag} eyebrow", s.get("eyebrow"), required=True, max_len=28)
    img = s.get("image")
    if not isinstance(img, dict):
        errors.append(f"{tag} image 必须是对象（src / alt / caption / ratio / focus）。")
        return
    _check_text(errors, f"{tag} image.src", img.get("src"), required=True, max_len=160)
    _check_text(errors, f"{tag} image.alt", img.get("alt"), required=True, max_len=60)
    _check_text(errors, f"{tag} image.caption", img.get("caption"), max_len=56)
    ratio = img.get("ratio", "3:2")
    if ratio not in IMAGE_RATIOS:
        errors.append(f"{tag} image.ratio 只能是 {' / '.join(IMAGE_RATIOS)}。")
    focus = img.get("focus", "center")
    if focus not in IMAGE_FOCUS:
        errors.append(f"{tag} image.focus 只能是 {' / '.join(IMAGE_FOCUS)}。")
    src = img.get("src")
    if not isinstance(src, str) or not clean_text(src) or base_dir is None:
        return
    src = clean_text(src)
    if "://" in src:
        errors.append(f"{tag} image.src 不支持 URL，只接受 deck.json 同目录树下的本地文件。")
        return
    path = resolve_image(base_dir, src)
    if not path.is_file():
        errors.append(f"{tag} 找不到图片文件：{src}（路径相对 deck.json 所在目录）。")
        return
    data = path.read_bytes()
    size = len(data)
    total[0] += size
    if size > IMAGE_MAX_BYTES:
        errors.append(
            f"{tag} 图片 {src} 为 {size / 1024:.0f} KB，超过单张上限 {IMAGE_MAX_BYTES // 1024} KB；"
            "先运行 scripts/prep_image.py 裁剪压缩。"
        )
    if total[0] > IMAGE_TOTAL_MAX_BYTES and not total[1]:
        total[1] = True
        errors.append(
            f"{tag} 之前图片累计已超过 {IMAGE_TOTAL_MAX_BYTES // (1024 * 1024)} MB，单文件 HTML 会过重、翻页变卡；"
            "减少张数或压缩后再试。"
        )
    try:
        info = image_info(data)
    except ImageError as exc:
        errors.append(f"{tag} {src}：{exc}")
        return
    if info["orientation"] != 1:
        errors.append(
            f"{tag} {src} 带 EXIF 旋转标记（orientation={info['orientation']}）；"
            "先运行 scripts/prep_image.py 重新导出，否则 HTML 与 PPTX 的方向会不一致。"
        )
    if min(info["width"], info["height"]) < IMAGE_MIN_EDGE:
        errors.append(
            f"{tag} {src} 分辨率 {info['width']}×{info['height']} 偏小（短边至少 {IMAGE_MIN_EDGE}px），"
            "放大到图版尺寸会发虚。"
        )


def _validate_meta(errors: list[str], where: str, meta) -> None:
    if meta is None:
        return
    if not isinstance(meta, list) or len(meta) > 3:
        errors.append(f"{where} 必须是最多 3 项的数组，每项形如 {{\"k\":\"主题\",\"v\":\"SEAM 01\"}}。")
        return
    for j, item in enumerate(meta, start=1):
        if not isinstance(item, dict):
            errors.append(f"{where}[{j}] 必须是对象。")
            continue
        _check_text(errors, f"{where}[{j}].k", item.get("k"), required=True, max_len=8)
        _check_text(errors, f"{where}[{j}].v", item.get("v"), required=True, max_len=16)
