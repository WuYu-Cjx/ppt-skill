#!/usr/bin/env python3
"""Render a deck JSON into a native, editable PowerPoint file with SEAM styling.

All layouts are built from OOXML primitives; only the image plate layout
embeds a local photograph (declared in deck.json), cropped with a:srcRect and
rendered grayscale. Adjacent slides share named objects (background, folio,
title roles) and carry a native "morph" transition, so PowerPoint 2019 /
Microsoft 365 plays a continuous one-take transition; older readers receive a
fade fallback.
"""
from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

from deck_core import (
    IMAGE_RATIOS, PLATE_BORDER, PLATE_CAPTION_GAP, PLATE_CAPTION_TOP, PLATE_HEIGHT,
    PLATE_LEFT, PLATE_MAT, PLATE_TOP, PLATE_WIDTH_MAX, DeckError, clean_text, cover_crop,
    fmt_number, footer_left, image_info, load_deck, resolve_image, slide_aria_title,
    slide_tone, weighted_len,
)
from pptx_writer import PptxPackage, SlideBuilder

PX_PER_COL = 1392
RAIL_GAP = 28


# --------------------------------------------------------------------------
# Utilities
# --------------------------------------------------------------------------

def _cfg(tone: str, theme: dict) -> dict:
    c = {k: v.lstrip("#").upper() for k, v in theme["colors"].items()}
    if tone == "light":
        return {
            "bg": c["paper"], "fg": c["ink"], "fg2": c["smoke"], "fg3": c["smoke"],
            "rule": (c["ink"], 16000), "wm": (c["ink"], 6500),
            "quote_mark": c["fog"],
        }
    return {
        "bg": c["ink"], "fg": c["white"], "fg2": c["on_dark"], "fg3": c["mist"],
        "rule": (c["white"], 16000), "wm": ("1E1E21", None),
        "quote_mark": ("2A2A2E", None),
    }


def _est_lines(text, size: float, width: float) -> int:
    total = 0
    for line in clean_text(text).split("\n"):
        w = weighted_len(line) * size
        total += max(1, int(math.ceil(w / max(1.0, width - 2))))
    return max(1, total)


def _line(sb: SlideBuilder, name: str, x: float, y: float, w: float, h: float, color: str, alpha: int | None):
    sb.rect(name, x, y, w, h, fill=color, alpha=alpha)


def _rule(sb: SlideBuilder, name: str, x: float, y: float, w: float, cfg: dict, h: float = 1.0, strong: bool = False):
    c, a = cfg["rule"]
    sb.rect(name, x, y, w, h, fill=(cfg["fg"] if strong else c), alpha=(None if strong else a))


def _draw_eyebrow(sb: SlideBuilder, text: str, cfg: dict, *, center: bool = False) -> None:
    if not text:
        return
    if center:
        # Center the hairline + label as one optical unit.
        approx = 0.0
        for ch in clean_text(text):
            approx += (1.0 if ord(ch) > 0x2E7F else 0.64) * 17 * 1.07
        total = 26 + 14 + approx
        start = 800 - total / 2
        sb.rect("Eyebrow_Rule", start, 86.5, 26, 2, fill=cfg["fg"])
        sb.text("Eyebrow", start + 40, 72, 1320 - start - 100, 28, text, size=17, color=cfg["fg2"],
                font="mono", bold=True, tracking=0.1, align="l", line_height=1.2, anchor="ctr", wrap=False)
        return
    sb.rect("Eyebrow_Rule", 104, 86.5, 26, 2, fill=cfg["fg"])
    sb.text("Eyebrow", 144, 72, 1352, 28, text, size=17, color=cfg["fg2"], font="mono", bold=True,
            tracking=0.1, align="l", line_height=1.2, anchor="ctr", wrap=False)


def _draw_folio(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    c, a = cfg["rule"]
    sb.rect("Folio_Rule", 104, 818, 1392, 1, fill=c, alpha=a)
    sb.text("Folio_Left", 104, 831, 1080, 28, footer_left(s, deck), size=17, color=cfg["fg3"], font="mono",
            bold=True, tracking=0.05, line_height=1.2, anchor="ctr", wrap=False)
    sb.text("Folio_Right", 1296, 831, 200, 28, f"{i + 1:03d} / {n:03d}", size=17, color=cfg["fg2"],
            font="mono", bold=True, tracking=0.1, align="r", line_height=1.2, anchor="ctr", wrap=False)


# --------------------------------------------------------------------------
# Cover / closing
# --------------------------------------------------------------------------

def _title_weight(title: str) -> float:
    return max(weighted_len(line) for line in clean_text(title).split("\n"))


def _title_tracking(size: float) -> float:
    if size >= 132:
        return -0.05
    if size >= 104:
        return -0.04
    if size >= 82:
        return -0.03
    return -0.02


def _cover_type(title: str, closing: bool = False, center: bool = False) -> tuple[float, float, str]:
    """Display size from the widest line. Mirrors build_html._cover_title_class."""
    if center and not closing:
        w = weighted_len(title)
        if w <= 4:
            return 188, 0.94, "xl"
        if w <= 7:
            return 132, 0.98, "lg"
        if w <= 10:
            return 104, 1.04, "md"
        return 82, 1.08, "sm"
    w = _title_weight(title)
    if closing:
        if w <= 4:
            return 132, 0.98, "lg"
        if w <= 6:
            return 104, 1.04, "md"
        if w <= 7:
            return 82, 1.08, "sm"
        return 68, 1.12, "sm"
    if w <= 3:
        return 188, 0.94, "xl"
    if w <= 4:
        return 132, 0.98, "lg"
    if w <= 6:
        return 104, 1.04, "md"
    if w <= 7:
        return 82, 1.08, "sm"
    return 68, 1.12, "sm"


def _meta_height(center: bool = False) -> float:
    return 17 * 1.2 + 9 + 19 * 1.45


def _draw_meta(sb: SlideBuilder, items, top: float, width: float, x0: float, align: str, cfg: dict) -> None:
    cols = len(items)
    gap = 22
    colw = (width - gap * (cols - 1)) / cols
    for j, it in enumerate(items):
        x = x0 + j * (colw + gap)
        sb.text(f"Meta_{j + 1}_K", x, top, colw, 21, it.get("k", ""), size=14, color=cfg["fg3"], font="mono",
                bold=True, tracking=0.16, align=align, line_height=1.2, wrap=False)
        sb.text(f"Meta_{j + 1}_V", x, top + 26, colw, 32, it.get("v", ""), size=19, color=cfg["fg"],
                align=align, line_height=1.45, wrap=False)


def _draw_cover(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    align = s.get("align", "left")
    center = align == "center"
    size, lh, _ = _cover_type(s["title"], center=center)
    lines = clean_text(s["title"]).split("\n")
    title_h = size * lh * max(1, len(lines))
    latin = s.get("latin") or ""
    sub = s.get("subtitle") or ""
    meta = s.get("meta") or []
    mt_latin = 26 if center else 34
    mt_sub = 26 if center else 28

    if center:
        gap_top = 64 + 20.4
        bottom_edge = 850.0
    else:
        gap_top = 76 + 20.4
        bottom_edge = 846.0

    meta_h = _meta_height() if meta else 0.0
    meta_top = bottom_edge - meta_h
    sub_w = 760 if center else 548
    sub_lines = _est_lines(sub, 30, sub_w) if sub else 0
    main_total = 10.0
    if title_h:
        main_total += title_h
    if latin:
        main_total += mt_latin + 19.2
    if sub:
        main_total += mt_sub + sub_lines * 48

    main_top = gap_top + (meta_top - gap_top - main_total) / 2
    y = main_top + 10.0

    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg, center=center)
    sb.text("Hero_Title", 140 if center else 104, y, 1320 if center else 620, title_h + 24, s["title"], size=size,
            color=cfg["fg"], bold=True, tracking=_title_tracking(size),
            align="ctr" if center else "l", line_height=lh)
    y += title_h
    if latin:
        y += mt_latin
        sb.text("Hero_Latin", 140 if center else 104, y, 1320 if center else 620, 24, latin, size=16, color=cfg["fg3"],
                font="mono", bold=True, tracking=0.32, align="ctr" if center else "l", line_height=1.2, wrap=False)
        y += 19.2
    if sub:
        y += mt_sub
        sb.text("Hero_Subtitle", 526 if center else 104, y, sub_w, sub_lines * 48 + 8, sub, size=30, color=cfg["fg2"],
                align="ctr" if center else "l", line_height=1.6)
    if meta:
        _draw_meta(sb, meta, meta_top, 780 if center else 620, 410 if center else 104,
                   "ctr" if center else "l", cfg)


def _draw_closing(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    size, lh, _ = _cover_type(s["title"], closing=True)
    lines = clean_text(s["title"]).split("\n")
    title_h = size * lh * max(1, len(lines))
    latin = s.get("latin") or ""
    sub = s.get("subtitle") or ""
    meta = s.get("meta") or []

    gap_top = 76 + 20.4
    bottom_edge = 900 - 112
    meta_h = _meta_height() if meta else 0.0
    meta_top = bottom_edge - meta_h
    sub_lines = _est_lines(sub, 30, 548) if sub else 0
    main_total = 10.0 + title_h
    if latin:
        main_total += 34 + 19.2
    if sub:
        main_total += 26 + sub_lines * 48
    main_top = gap_top + (meta_top - gap_top - main_total) / 2
    y = main_top + 10

    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    sb.text("Hero_Title", 104, y, 620, title_h + 24, s["title"], size=size, color=cfg["fg"], bold=True,
            tracking=_title_tracking(size), line_height=lh)
    y += title_h
    if latin:
        y += 34
        sb.text("Hero_Latin", 104, y, 620, 24, latin, size=16, color=cfg["fg3"], font="mono", bold=True,
                tracking=0.32, line_height=1.2, wrap=False)
        y += 19.2
    if sub:
        y += 26
        sb.text("Hero_Subtitle", 104, y, 548, sub_lines * 48 + 8, sub, size=30, color=cfg["fg2"], line_height=1.6)
    if meta:
        _draw_meta(sb, meta, meta_top, 620, 104, "l", cfg)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# TOC
# --------------------------------------------------------------------------

def _draw_toc(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    sb.text("Page_Title", 104, 110, 620, 112, s.get("title") or "目录", size=88, color=cfg["fg"], bold=True,
            tracking=-0.04, line_height=1.08, wrap=False)
    if s.get("lead"):
        sb.text("TOC_Lead", 700, 138, 700, 112, s["lead"], size=22, color=cfg["fg2"], line_height=1.58)

    items = s["items"]
    dense = len(items) > 4
    top, height, width = 268.0, 518.0, 1392.0
    row_h = height / len(items)
    for j, it in enumerate(items):
        ry = top + j * row_h
        _rule(sb, f"TOC_RowLine_{j + 1}", 104, ry, width, cfg)
        cy = ry + row_h / 2
        num_size = 27 if dense else 31
        name_size = 34 if dense else 40
        desc_size = 19 if dense else 21
        gap_after = 4 if dense else 7
        title_h = name_size * 1.22
        desc_h = desc_size * 1.5
        block_h = title_h + gap_after + desc_h
        ty = cy - block_h / 2
        sb.text(f"TOC_{j + 1}_No", 104, cy - 24, 78, 48, it["no"], size=num_size, color=cfg["fg2"], font="serif",
                italic=True, line_height=1.2, anchor="ctr", wrap=False)
        sb.text(f"TOC_{j + 1}_Title", 198, ty - 3, 760, title_h + 8, it["title"], size=name_size, color=cfg["fg"],
                bold=True, tracking=-0.022, line_height=1.22, wrap=False)
        sb.text(f"TOC_{j + 1}_Desc", 198, ty + title_h + gap_after - 3, 780, desc_h + 8, it.get("desc", ""),
                size=desc_size, color=cfg["fg2"], line_height=1.5, wrap=False)
        sb.text(f"TOC_{j + 1}_Page", 1388, cy - 14, 108, 28, it["page"], size=17, color=cfg["fg2"], font="mono",
                bold=True, tracking=0.08, align="r", line_height=1.2, anchor="ctr", wrap=False)
    _rule(sb, "TOC_RowLine_End", 104, top + height, width, cfg)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Section / statement
# --------------------------------------------------------------------------

def _draw_section(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    wm_col, wm_a = cfg["wm"]
    sb.text("Section_No", 88, 116, 700, 330, s["no"], size=300, color=wm_col, alpha=wm_a, font="serif",
            italic=True, line_height=1.0, wrap=False)
    w = weighted_len(s["title"])
    size, top = (88, 418) if w <= 12 else (76, 440)
    sb.text("Page_Title", 104, top, 1300, 220, s["title"], size=size, color=cfg["fg"], bold=True,
            tracking=-0.04, line_height=1.06)
    if s.get("body"):
        sb.text("Section_Body", 104, 636, 760, 112, s["body"], size=27, color=cfg["fg2"], line_height=1.65)
    _draw_folio(sb, deck, s, i, n, cfg)


def _draw_statement(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["text"])
    if w <= 30:
        size, lh, tr = 92, 1.30, -0.04
    elif w <= 42:
        size, lh, tr = 78, 1.32, -0.04
    else:
        size, lh, tr = 66, 1.36, -0.03
    sb.text("Statement_Text", 100, 184, 1350, 400, s["text"], size=size, color=cfg["fg"], bold=True,
            tracking=tr, line_height=lh)
    if s.get("support"):
        sb.rect("Statement_Rule", 104, 612, 64, 2, fill=cfg["fg"])
        sb.text("Statement_Support", 104, 634, 800, 130, s["support"], size=27, color=cfg["fg2"], line_height=1.66)
    if s.get("note"):
        sb.text("Statement_Note", 1136, 634, 360, 90, s["note"], size=17, color=cfg["fg3"], font="mono", bold=True,
                tracking=0.08, align="r", line_height=1.55)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Points
# --------------------------------------------------------------------------

def _draw_points(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    items = s["items"]
    lead = s.get("lead")
    w = weighted_len(s["title"])
    tsize = 72
    if not lead and w > 16:
        tsize = 64
    sb.text("Page_Title", 104, 116, 860 if lead else 1340, 110, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)
    if lead:
        sb.text("Points_Lead", 1000, 124, 496, 92, lead, size=22, color=cfg["fg2"], line_height=1.55)

    ncol = len(items)
    grid_top = {2: 352.0, 3: 336.0, 4: 316.0}[ncol]
    offsets = {2: [0, 36], 3: [0, 36, 72], 4: [0, 20, 40, 60]}[ncol]
    colw = (1392 - 24 * (ncol - 1)) / ncol
    title_size = {2: 42, 3: 36, 4: 31}[ncol]
    body_size = {2: 25, 3: 23, 4: 21}[ncol]
    body_lh = 1.66 if ncol < 4 else 1.62
    for j, it in enumerate(items):
        x = 104 + j * (colw + 24)
        y = grid_top + offsets[j]
        sb.rect(f"Point_{j + 1}_Rule", x, y, colw, 1, fill=cfg["fg"], alpha=88000)
        sb.text(f"Point_{j + 1}_No", x, y + 19, colw, 22, it.get("no") or f"{j + 1:02d}", size=17, color=cfg["fg2"],
                font="mono", bold=True, tracking=0.14, line_height=1.0)
        ty = y + 57
        sb.text(f"Point_{j + 1}_Title", x, ty - 4, colw, 54, it["title"], size=title_size, color=cfg["fg"], bold=True,
                tracking=-0.022, line_height=1.26)
        title_lines = _est_lines(it["title"], title_size, colw)
        by = ty + title_lines * title_size * 1.26 + 14
        sb.text(f"Point_{j + 1}_Body", x, by, colw, 260, it["body"], size=body_size, color=cfg["fg2"],
                line_height=body_lh)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Metrics
# --------------------------------------------------------------------------

def _draw_metrics(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["title"])
    tsize = 72 if w <= 14 else (64 if w <= 18 else 56)
    sb.text("Page_Title", 104, 116, 1250, 110, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)

    # Metrics column: first card gets 1.27x of the remaining two.
    col_top, col_h = 280.0, 520.0
    total_flex = 1.27 + (len(s["metrics"]) - 1) * 1.0
    unit_h = col_h / total_flex
    seg_h = [unit_h * 1.27] + [unit_h] * (len(s["metrics"]) - 1)
    cy = col_top
    for j, m in enumerate(s["metrics"]):
        first = j == 0
        h = seg_h[j]
        if first:
            sb.rect(f"Metric_{j + 1}_Rule", 104, cy, 492, 1, fill=cfg["fg3"])
        else:
            c, a = cfg["rule"]
            sb.rect(f"Metric_{j + 1}_Rule", 104, cy, 492, 1, fill=c, alpha=a)
        vsize = 128 if first else 86
        note = m.get("note") or ""
        label = m.get("label") or ""
        content_h = vsize + 10 + _est_lines(label, 21, 492) * 21 * 1.35 + (4 + _est_lines(note, 18, 492) * 18 * 1.4 if note else 0)
        vy = cy + (h - content_h) / 2 - 2
        sb.text(f"Metric_{j + 1}_Value", 104, vy - (6 if first else 3), 492, vsize + 20, m["value"], size=vsize,
                color=cfg["fg"], font="serif", line_height=1.0, wrap=False)
        ly = vy + vsize + 10
        sb.text(f"Metric_{j + 1}_Label", 104, ly, 492, 60, label, size=21, color=cfg["fg"], bold=True,
                line_height=1.35)
        if note:
            ny = ly + _est_lines(label, 21, 492) * 21 * 1.35 + 2
            sb.text(f"Metric_{j + 1}_Note", 104, ny, 492, 60, note, size=18, color=cfg["fg3"], line_height=1.4)
        cy += h

    # Bar chart
    chart = s["chart"]
    bars = chart["bars"]
    x0, top, width = 670.0, 286.0, 826.0
    sb.text("Chart_Title", x0, 278, 560, 26, chart["title"], size=17, color=cfg["fg2"], font="mono", bold=True,
            tracking=0.14, line_height=1.2, anchor="ctr", wrap=False)
    sb.text("Chart_Unit", x0 + width - 420, 278, 420, 26, chart.get("unit", ""), size=16, color=cfg["fg3"], font="mono",
            bold=True, line_height=1.2, align="r", anchor="ctr", wrap=False)
    head_y = 320.4
    c, a = cfg["rule"]
    sb.rect("Chart_HeadRule", x0, head_y, width, 1, fill=c, alpha=a)
    max_v = chart.get("max")
    if not isinstance(max_v, (int, float)) or isinstance(max_v, bool):
        peak = max(float(b["value"]) for b in bars)
        max_v = peak * 1.12 if peak > 0 else 1
    peak_val = max(float(b["value"]) for b in bars)
    suffix = chart.get("value_suffix", "")
    row_h = 82.0
    track_x, track_w, value_w, label_w, bar_gap = 902.0, 482.0, 92.0, 212.0, 20.0
    for j, b in enumerate(bars):
        ry = head_y + j * row_h
        rcy = ry + row_h / 2
        pct = max(0.0, min(100.0, float(b["value"]) / float(max_v) * 100.0))
        name = f"Chart_Row_{j + 1}"
        sb.text(f"{name}_Label", x0, rcy - 24, label_w, 48, b["label"], size=22, color=cfg["fg"],
                line_height=1.35, anchor="ctr", wrap=False)
        sb.rect(f"{name}_Track", track_x, rcy - 1, track_w, 2, fill=c, alpha=a)
        lead = abs(float(b["value"]) - peak_val) < 1e-9
        bw = max(1.0, track_w * pct / 100.0)
        sb.rect(f"{name}_Fill", track_x, rcy - 5, bw, 10, fill=cfg["fg"] if lead else cfg["fg3"])
        sb.text(f"{name}_Value", x0 + width - value_w, rcy - 24, value_w, 48,
                f"{fmt_number(b['value'])}{suffix}", size=32, color=cfg["fg"], font="serif",
                align="r", line_height=1.0, anchor="ctr", wrap=False)
        sb.rect(f"{name}_Rule", x0, ry + row_h, width, 1, fill=c, alpha=a)
    if chart.get("foot"):
        fy = head_y + len(bars) * row_h + 16
        sb.text("Chart_Foot", x0, fy, width, 26, chart["foot"], size=15, color=cfg["fg3"], font="mono", bold=True,
                tracking=0.1, line_height=1.3)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Compare
# --------------------------------------------------------------------------

def _draw_compare_side(sb: SlideBuilder, block: dict, x: float, y: float, width: float, *,
                       prefix: str, cfg: dict) -> None:
    sb.text(f"{prefix}_Kicker", x, y, width, 26, block["kicker"], size=17, color=cfg["fg2"], font="mono", bold=True,
            tracking=0.14, line_height=1.2, wrap=False)
    ty = y + 36
    sb.text(f"{prefix}_Title", x, ty - 4, width, 130, block["title"], size=46, color=cfg["fg"], bold=True,
            tracking=-0.025, line_height=1.22)
    title_lines = _est_lines(block["title"], 46, width)
    ly = ty + title_lines * 46 * 1.22 + 34
    isize = 22 if prefix == "CmpR" else 24
    mb = 16 if prefix == "CmpR" else 20
    for j, p in enumerate(block["points"]):
        sb.rect(f"{prefix}_Dash_{j + 1}", x, ly + 16, 12, 1.5, fill=cfg["fg2"])
        sb.text(f"{prefix}_Point_{j + 1}", x + 28, ly - 3, width - 28, 90, p, size=isize, color=cfg["fg"],
                line_height=1.55)
        ly += _est_lines(p, isize, width - 28) * isize * 1.55 + mb


def _draw_compare(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["title"])
    tsize = 64 if w <= 8 else 56
    sb.text("Page_Title", 104, 116, 670, 160, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)
    rule_c, rule_a = cfg["rule"]
    sb.rect("Compare_Panel", 820, 222, 676, 572, fill=None, line=(rule_c, rule_a, 1.0))
    _draw_compare_side(sb, s["left"], 104, 300, 620, prefix="CmpL", cfg=cfg)
    _draw_compare_side(sb, s["right"], 874, 266, 568, prefix="CmpR", cfg=cfg)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Split
# --------------------------------------------------------------------------

def _draw_split(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["title"])
    tsize = 68 if w <= 10 else 56
    sb.text("Page_Title", 104, 116, 704, 170, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)

    body = s["body"]
    sb.text("Split_Body", 104, 300, 860, 190, body, size=26, color=cfg["fg2"], line_height=1.68)
    pts = s.get("points") or []
    if pts:
        body_lines = _est_lines(body, 26, 860)
        ly = max(462.0, 304 + body_lines * 26 * 1.68 + 24)
        for j, p in enumerate(pts):
            _rule(sb, f"Split_RowLine_{j + 1}", 104, ly, 860, cfg)
            sb.text(f"Split_Row_{j + 1}_Idx", 104, ly + 14, 54, 34, f"{j + 1:02d}", size=16, color=cfg["fg2"], font="mono",
                    bold=True, tracking=0.1, line_height=1.9, wrap=False)
            lines = _est_lines(p, 23, 806)
            sb.text(f"Split_Row_{j + 1}_Text", 158, ly + 13, 806, lines * 23 * 1.5 + 10, p, size=23, color=cfg["fg"],
                    line_height=1.5)
            ly += 17 + lines * 23 * 1.5 + 16
        _rule(sb, "Split_RowLine_End", 104, ly, 860, cfg)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Image plate
# --------------------------------------------------------------------------

def _draw_image(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict,
                base_dir: Path | None = None) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    img = s["image"]
    path = resolve_image(base_dir or Path("."), img["src"])
    data = path.read_bytes()
    info = image_info(data)
    ratio = IMAGE_RATIOS[img.get("ratio", "3:2")]
    fw = PLATE_HEIGHT * ratio
    fh = float(PLATE_HEIGHT)
    if fw > PLATE_WIDTH_MAX:
        fw = PLATE_WIDTH_MAX
        fh = fw / ratio
    inset = PLATE_MAT + PLATE_BORDER
    px, py = PLATE_LEFT + inset, PLATE_TOP + inset
    pw, ph = fw - 2 * inset, fh - 2 * inset
    crop = cover_crop(info["width"], info["height"], pw, ph, img.get("focus", "center"))
    sb.picture("Plate_Photo", px, py, pw, ph, data, info["ext"], crop=crop, gray=True)
    rc, ra = cfg["rule"]
    sb.rect("Plate_Frame", PLATE_LEFT, PLATE_TOP, fw, fh, fill=None, line=(rc, ra, PLATE_BORDER))
    caption = clean_text(img.get("caption", ""))
    if caption:
        sb.text("Plate_Caption", PLATE_LEFT, PLATE_CAPTION_TOP, PLATE_WIDTH_MAX, 30, caption, size=18,
                color=cfg["fg2"], line_height=1.55, wrap=False)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Quote
# --------------------------------------------------------------------------

def _draw_quote(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    q = s["quote"]
    w = weighted_len(q)
    size = 62 if w <= 32 else (54 if w <= 42 else 46)
    lh = 1.40 if size >= 62 else (1.40 if size == 54 else 1.44)
    qc, qa = cfg["quote_mark"] if isinstance(cfg["quote_mark"], tuple) else (cfg["quote_mark"], None)
    sb.text("Quote_Mark", 240, 182, 1120, 130, "\u201c", size=186, color=qc, alpha=qa, font="serif", italic=True,
            align="ctr", line_height=0.84, wrap=False)
    ty = 290.0
    sb.text("Quote_Text", 240, ty, 1120, 340, q, size=size, color=cfg["fg"], bold=True, tracking=-0.025,
            align="ctr", line_height=lh)
    if s.get("source"):
        lines = _est_lines(q, size, 1120)
        ry = ty + lines * size * lh + 40
        sb.rect("Quote_Rule", 772, ry, 56, 2, fill=cfg["fg"])
        sb.text("Quote_Source", 240, ry + 22, 1120, 30, s["source"], size=17, color=cfg["fg2"], font="mono",
                bold=True, tracking=0.16, align="ctr", line_height=1.5)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Table / timeline
# --------------------------------------------------------------------------

def _draw_table(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["title"])
    tsize = 72 if w <= 16 else (64 if w <= 20 else 56)
    sb.text("Page_Title", 104, 116, 1392, 110, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)
    headers, rows = s["headers"], s["rows"]
    cols = len(headers)
    widths = s.get("widths") or [1 / cols] * cols
    usable = 1392 - RAIL_GAP * (cols - 1)
    cws = [usable * float(x) for x in widths]
    top = 246.0 if len(rows) >= 6 else 264.0
    head_h = 54.0
    row_h = 76.0 if len(rows) >= 6 else 82.0
    cell_size = 21 if len(rows) >= 6 else 22
    # header
    x = 104.0
    for j, htext in enumerate(headers):
        sb.text(f"Table_Head_{j + 1}", x, top, cws[j], head_h - 14, htext, size=16, color=cfg["fg2"], font="mono",
                bold=True, tracking=0.1, line_height=1.3, anchor="b", wrap=False)
        x += cws[j] + RAIL_GAP
    sb.rect("Table_HeadRule", 104, top + head_h, 1392, 1.5, fill=cfg["fg"])
    c, a = cfg["rule"]
    for r_i, row in enumerate(rows):
        ry = top + head_h + r_i * row_h
        x = 104.0
        for c_i, cell in enumerate(row):
            sb.text(f"Table_R{r_i + 1}_C{c_i + 1}", x, ry, cws[c_i], row_h, cell, size=cell_size, color=cfg["fg"],
                    bold=(c_i == 0), line_height=1.45, anchor="ctr")
            x += cws[c_i] + RAIL_GAP
        sb.rect(f"Table_RowRule_{r_i + 1}", 104, ry + row_h, 1392, 1, fill=c, alpha=a)
    if s.get("note"):
        ny = top + head_h + len(rows) * row_h + 18
        sb.text("Table_Note", 104, ny, 1392, 60, s["note"], size=18, color=cfg["fg2"], line_height=1.55)
    _draw_folio(sb, deck, s, i, n, cfg)


def _draw_timeline(sb: SlideBuilder, deck: dict, s: dict, i: int, n: int, cfg: dict) -> None:
    _draw_eyebrow(sb, s.get("eyebrow", ""), cfg)
    w = weighted_len(s["title"])
    tsize = 64 if w <= 16 else 56
    sb.text("Page_Title", 104, 116, 1120, 110, s["title"], size=tsize, color=cfg["fg"], bold=True,
            tracking=-0.035, line_height=1.08)
    c, a = cfg["rule"]
    sb.rect("TL_Line", 104, 454, 1392, 1, fill=c, alpha=a)
    for j, st in enumerate(s["steps"]):
        x = 104 + j * 348
        sb.text(f"TL_{j + 1}_No", x, 280, 310, 104, st["no"], size=86, color=cfg["fg"], font="serif", italic=True,
                tracking=-0.02, line_height=1.0, wrap=False)
        # Ring in the page colour keeps the node visually detached from the rail.
        sb.rect(f"TL_{j + 1}_NodeRing", x - 5, 441, 25, 25, fill=cfg["bg"])
        sb.rect(f"TL_{j + 1}_Node", x, 446, 15, 15, fill=cfg["fg"])
        sb.text(f"TL_{j + 1}_Title", x, 486, 310, 52, st["title"], size=31, color=cfg["fg"], bold=True,
                tracking=-0.02, line_height=1.28)
        sb.text(f"TL_{j + 1}_Body", x, 536, 300, 150, st["body"], size=22, color=cfg["fg2"], line_height=1.65)
    _draw_folio(sb, deck, s, i, n, cfg)


# --------------------------------------------------------------------------
# Dispatch
# --------------------------------------------------------------------------

DRAWERS = {
    "cover": _draw_cover, "toc": _draw_toc, "section": _draw_section, "statement": _draw_statement,
    "points": _draw_points, "metrics": _draw_metrics, "compare": _draw_compare, "split": _draw_split,
    "image": _draw_image, "quote": _draw_quote, "table": _draw_table, "timeline": _draw_timeline,
    "closing": _draw_closing,
}


def build_pptx(deck: dict, theme: dict, output: Path, *, transition_ms: int | None = None,
               base_dir: Path | None = None) -> None:
    slides = deck["slides"]
    n = len(slides)
    ms = transition_ms if transition_ms is not None else int(theme.get("motion", {}).get("pptx_duration_ms", 700))
    builders: list[SlideBuilder] = []
    for idx, s in enumerate(slides):
        tone = slide_tone(s)
        cfg = _cfg(tone, theme)
        sb = SlideBuilder(cfg["bg"], theme, transition_ms=ms, first=(idx == 0))
        if s["type"] == "image":
            _draw_image(sb, deck, s, idx, n, cfg, base_dir)
        else:
            DRAWERS[s["type"]](sb, deck, s, idx, n, cfg)
        builders.append(sb)
    PptxPackage(builders, deck.get("meta", {}), theme).write(output)


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a SEAM PowerPoint presentation (.pptx).")
    ap.add_argument("--input", "-i", required=True, help="deck JSON path")
    ap.add_argument("--output", "-o", required=True, help="output PPTX path")
    ap.add_argument("--theme", default=None, help="override theme id")
    ap.add_argument("--transition-ms", type=int, default=None, help="Morph duration in ms (0 disables)")
    args = ap.parse_args()
    try:
        deck, theme = load_deck(Path(args.input), args.theme)
        out = Path(args.output)
        build_pptx(deck, theme, out, transition_ms=args.transition_ms,
                   base_dir=Path(args.input).resolve().parent)
    except DeckError as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 2
    print(f"[pptx] {out}  ({out.stat().st_size / 1024:.1f} KB, {len(deck['slides'])} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
