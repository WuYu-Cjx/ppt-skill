#!/usr/bin/env python3
"""Render a deck JSON into a single-file, zero-dependency HTML presentation."""
from __future__ import annotations

import argparse
import base64
import sys
from pathlib import Path

from deck_core import (
    IMAGE_RATIOS, PLATE_CAPTION_TOP, PLATE_HEIGHT, PLATE_LEFT, PLATE_TOP, PLATE_WIDTH_MAX,
    DeckError, br, clean_text, esc, fmt_number, footer_left, image_info, load_deck, one_line,
    resolve_image, slide_aria_title, slide_tone, weighted_len,
)

FOCUS_CSS = {
    "center": "50% 50%",
    "top": "50% 0%",
    "bottom": "50% 100%",
    "left": "0% 50%",
    "right": "100% 50%",
}


def eyebrow(text: str) -> str:
    return f'<div class="eyebrow" data-k="Eyebrow">{esc(text)}</div>'


def folio(deck: dict, slide: dict, i: int, n: int) -> str:
    return (
        f'<div class="folio-rule" data-k="Folio_Rule" aria-hidden="true"></div>'
        f'<div class="folio-left" data-k="Folio_Left">{esc(footer_left(slide, deck))}</div>'
        f'<div class="folio-right" data-k="Folio_Right">{i + 1:03d} / {n:03d}</div>'
    )


def _title_weight(title: str) -> float:
    """Widest line of a (possibly pre-broken) title, in em units."""
    return max(weighted_len(line) for line in clean_text(title).split("\n"))


def _cover_title_class(title: str, closing: bool = False, align: str = "left") -> str:
    """Pick the display size from the widest line, not the whole title.

    Centred covers span 1320px; left covers and closings span 620px, so they
    step down earlier — a single line never has to wrap by accident.
    """
    if align == "center" and not closing:
        w = weighted_len(title)
        if w <= 4:
            return "size-xl"
        if w <= 7:
            return "size-lg"
        if w <= 10:
            return "size-md"
        return "size-sm"
    w = _title_weight(title)
    if closing:
        if w <= 4:
            return "size-lg"
        if w <= 6:
            return "size-md"
        if w <= 7:
            return "size-sm"
        return "size-xs"
    if w <= 3:
        return "size-xl"
    if w <= 4:
        return "size-lg"
    if w <= 6:
        return "size-md"
    if w <= 7:
        return "size-sm"
    return "size-xs"


def _statement_class(text: str) -> str:
    w = weighted_len(text)
    if w <= 30:
        return ""
    if w <= 42:
        return "size-md"
    return "size-sm"


def _quote_class(text: str) -> str:
    w = weighted_len(text)
    if w <= 32:
        return ""
    if w <= 42:
        return "size-md"
    return "size-sm"


def _meta_html(items) -> str:
    if not items:
        return ""
    cells = "".join(
        f'<div><div class="k">{esc(it.get("k", ""))}</div><div class="v">{esc(it.get("v", ""))}</div></div>'
        for it in items
    )
    return f'<div class="cover-meta" data-k="Meta">{cells}</div>'


def render_cover(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    align = s.get("align", "left")
    cls = f"slide slide--cover cover tone-{tone} cover--{align}"
    size = _cover_title_class(s["title"], align=align)
    copy = [eyebrow(s.get("eyebrow", ""))]
    main = [f'<h1 class="cover-title {size}" data-k="Hero_Title">{br(s["title"])}</h1>']
    if s.get("latin"):
        main.append(f'<div class="cover-latin" data-k="Hero_Latin">{esc(s["latin"])}</div>')
    if s.get("subtitle"):
        main.append(f'<p class="cover-sub" data-k="Hero_Subtitle">{br(s["subtitle"])}</p>')
    copy.append(f'<div class="cover-main">{"".join(main)}</div>')
    if s.get("meta"):
        copy.append(_meta_html(s["meta"]))
    return (
        f'<section class="{cls}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">'
        f'<div class="cover-copy">{"".join(copy)}</div>'
        '</section>'
    )


def render_toc(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    items = s["items"]
    dense = " toc--dense" if len(items) > 4 else ""
    title = s.get("title") or "目录"
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="h1" data-k="Page_Title">{esc(title)}</h1>',
    ]
    if s.get("lead"):
        parts.append(f'<p class="toc-lead" data-k="TOC_Lead">{br(s["lead"])}</p>')
    rows = []
    for j, it in enumerate(items):
        rows.append(
            f'<div class="toc-item" data-k="TOC_{j + 1}_Row">'
            f'<div class="toc-no">{esc(it["no"])}</div>'
            f'<div><div class="toc-name">{esc(it["title"])}</div>'
            f'<div class="toc-desc">{esc(it.get("desc", ""))}</div></div>'
            f'<div class="toc-page">{esc(it["page"])}</div>'
            '</div>'
        )
    parts.append(f'<div class="toc-list{dense}">{"".join(rows)}</div>')
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--toc toc tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_section(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    w = weighted_len(s["title"])
    hcls = "h1" if w <= 12 else "h1 h1--md"
    body = f'<p class="section-body" data-k="Section_Body">{br(s["body"])}</p>' if s.get("body") else ""
    return (
        f'<section class="slide slide--section section tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">'
        f'{eyebrow(s.get("eyebrow", ""))}'
        f'<div class="big-no" data-k="Section_No" aria-hidden="true">{esc(s["no"])}</div>'
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>'
        f'{body}'
        f'{folio(deck, s, i, n)}'
        '</section>'
    )


def render_statement(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    size = _statement_class(s["text"])
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="statement-text {size}" data-k="Statement_Text">{br(s["text"])}</h1>',
    ]
    if s.get("support"):
        parts.append(f'<p class="statement-support" data-k="Statement_Support">{br(s["support"])}</p>')
    if s.get("note"):
        parts.append(f'<div class="statement-note" data-k="Statement_Note">{br(s["note"])}</div>')
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--statement statement tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_points(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    items = s["items"]
    lead = s.get("lead")
    w = weighted_len(s["title"])
    hcls = "h1"
    if not lead and w > 16:
        hcls += " h1--md"
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
    ]
    if lead:
        parts.append(f'<p class="lead" data-k="Points_Lead">{br(lead)}</p>')
    cards = []
    for j, it in enumerate(items):
        offset = min(j, 3)
        cards.append(
            f'<div class="point offset-{offset}" data-k="Point_{j + 1}">'
            f'<span class="point-no">{esc(it.get("no") or f"{j + 1:02d}")}</span>'
            f'<h2 class="point-title">{br(it["title"])}</h2>'
            f'<p class="point-body">{br(it["body"])}</p>'
            '</div>'
        )
    parts.append(f'<div class="points-grid cols-{len(items)}">{"".join(cards)}</div>')
    parts.append(folio(deck, s, i, n))
    cls = f"slide slide--points points tone-{tone}" + ("" if lead else " no-lead")
    return f'<section class="{cls}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_metrics(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    w = weighted_len(s["title"])
    hcls = "h1" if w <= 14 else ("h1 h1--md" if w <= 18 else "h1 h1--sm")
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
    ]
    metrics = []
    for j, m in enumerate(s["metrics"]):
        note = f'<div class="metric-note">{br(m["note"])}</div>' if m.get("note") else ""
        metrics.append(
            f'<div class="metric" data-k="Metric_{j + 1}">'
            f'<div class="metric-value">{esc(m["value"])}</div>'
            f'<div class="metric-label">{br(m["label"])}</div>{note}</div>'
        )
    parts.append(f'<div class="metric-col">{"".join(metrics)}</div>')

    chart = s["chart"]
    bars = chart["bars"]
    max_v = chart.get("max")
    if not isinstance(max_v, (int, float)) or isinstance(max_v, bool):
        peak = max(float(b["value"]) for b in bars)
        max_v = peak * 1.12 if peak > 0 else 1
    peak_val = max(float(b["value"]) for b in bars)
    suffix = chart.get("value_suffix", "")
    rows = []
    for j, b in enumerate(bars):
        pct = max(0.0, min(100.0, float(b["value"]) / float(max_v) * 100.0))
        kind = "bar-fill--lead" if abs(float(b["value"]) - peak_val) < 1e-9 else "bar-fill--rest"
        rows.append(
            f'<div class="bar-row" data-k="Bar_{j + 1}">'
            f'<span class="bar-label">{esc(b["label"])}</span>'
            f'<span class="bar-track"><span class="bar-fill {kind}" style="width:{pct:.2f}%"></span></span>'
            f'<span class="bar-value">{esc(fmt_number(b["value"]))}{esc(suffix)}</span>'
            '</div>'
        )
    foot = f'<div class="chart-foot" data-k="Chart_Foot">{esc(chart["foot"])}</div>' if chart.get("foot") else ""
    parts.append(
        '<div class="chart">'
        f'<div class="chart-head" data-k="Chart_Head"><span class="chart-title">{esc(chart["title"])}</span>'
        f'<span class="chart-unit">{esc(chart.get("unit", ""))}</span></div>'
        f'{"".join(rows)}{foot}</div>'
    )
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--metrics metrics tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def _compare_side(block: dict, panel: bool = False) -> str:
    # The bordered panel is one morph unit; its contents fade with it.
    # The left column has no frame, so each line carries its own role.
    if panel:
        lis = "".join(f'<li>{br(p)}</li>' for p in block["points"])
        return (
            f'<div class="compare-kicker">{esc(block["kicker"])}</div>'
            f'<h2 class="compare-title">{br(block["title"])}</h2>'
            f'<ul class="point-list">{lis}</ul>'
        )
    lis = "".join(f'<li data-k="CmpL_Point_{j + 1}">{br(p)}</li>' for j, p in enumerate(block["points"]))
    return (
        f'<div class="compare-kicker" data-k="CmpL_Kicker">{esc(block["kicker"])}</div>'
        f'<h2 class="compare-title" data-k="CmpL_Title">{br(block["title"])}</h2>'
        f'<ul class="point-list">{lis}</ul>'
    )


def render_compare(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    w = weighted_len(s["title"])
    hcls = "h1" + (" h1--md" if w > 8 else "")
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
        f'<div class="compare-left">{_compare_side(s["left"])}</div>',
        f'<div class="compare-panel" data-k="Compare_Panel">{_compare_side(s["right"], panel=True)}</div>',
        folio(deck, s, i, n),
    ]
    return f'<section class="slide slide--compare compare tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_split(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    w = weighted_len(s["title"])
    hcls = "h1" if w <= 10 else "h1 h1--sm"
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
        f'<p class="split-body" data-k="Split_Body">{br(s["body"])}</p>',
    ]
    pts = s.get("points") or []
    if pts:
        lis = "".join(
            f'<li data-k="Split_Row_{j + 1}"><span class="idx">{j + 1:02d}</span><span>{esc(p)}</span></li>'
            for j, p in enumerate(pts)
        )
        parts.append(f'<ul class="split-list">{lis}</ul>')
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--split split tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_image(deck: dict, s: dict, i: int, n: int, base_dir: Path | None = None) -> str:
    tone = slide_tone(s)
    img = s["image"]
    path = resolve_image(base_dir or Path("."), img["src"])
    data = path.read_bytes()
    info = image_info(data)
    mime = "image/png" if info["format"] == "png" else "image/jpeg"
    uri = f"data:{mime};base64,{base64.b64encode(data).decode('ascii')}"
    ratio = IMAGE_RATIOS[img.get("ratio", "3:2")]
    focus = img.get("focus", "center")
    fh = PLATE_HEIGHT
    fw = fh * ratio
    if fw > PLATE_WIDTH_MAX:
        fw = PLATE_WIDTH_MAX
        fh = fw / ratio
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<figure class="plate-figure" data-k="Plate_Figure" style="width:{fw:.1f}px;height:{fh:.1f}px">'
        f'<img src="{uri}" alt="{esc(img["alt"])}" style="object-position:{FOCUS_CSS.get(focus, FOCUS_CSS["center"])}" '
        'decoding="async"></figure>',
    ]
    caption = clean_text(img.get("caption", ""))
    if caption:
        parts.append(f'<p class="plate-caption" data-k="Plate_Caption">{esc(caption)}</p>')
    parts.append(folio(deck, s, i, n))
    return (
        f'<section class="slide slide--image plate tone-{tone}" data-tone="{tone}" '
        f'data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'
    )


def render_quote(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    size = _quote_class(s["quote"])
    source = f'<div class="quote-source" data-k="Quote_Source">{br(s.get("source", ""))}</div>' if s.get("source") else ""
    for_line = f'<div class="quote-rule" data-k="Quote_Rule" aria-hidden="true"></div>' if s.get("source") else ""
    return (
        f'<section class="slide slide--quote quote tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">'
        '<div class="quote-wrap">'
        '<span class="quote-mark" data-k="Quote_Mark" aria-hidden="true">\u201c</span>'
        f'<blockquote class="{" ".join(x for x in ("quote-text", size) if x)}" data-k="Quote_Text">{br(s["quote"])}</blockquote>'
        f'{for_line}{source}'
        '</div>'
        f'{folio(deck, s, i, n)}'
        '</section>'
    )


def render_table(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    headers = s["headers"]
    rows = s["rows"]
    w = weighted_len(s["title"])
    hcls = "h1" if w <= 16 else ("h1 h1--md" if w <= 20 else "h1 h1--sm")
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
    ]
    widths = s.get("widths") or [1 / len(headers)] * len(headers)
    gap_total = 28 * (len(headers) - 1)
    cols = " ".join(f"{(1392 - gap_total) * float(x):.2f}px" for x in widths)
    th = "".join(f'<div class="tcell">{esc(h)}</div>' for h in headers)
    table_rows = [f'<div class="trow head" data-k="Table_Head" style="grid-template-columns:{cols}">{th}</div>']
    for r_i, row in enumerate(rows):
        tds = "".join(f'<div class="tcell">{br(cell)}</div>' for cell in row)
        table_rows.append(f'<div class="trow" data-k="Table_Row_{r_i + 1}" style="grid-template-columns:{cols}">{tds}</div>')
    note = f'<p class="table-note" data-k="Table_Note">{br(s["note"])}</p>' if s.get("note") else ""
    parts.append(f'<div class="table-wrap rows-{len(rows)}">{"".join(table_rows)}{note}</div>')
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--table table-slide tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_timeline(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    w = weighted_len(s["title"])
    hcls = "h1" if w <= 16 else "h1 h1--sm"
    parts = [
        eyebrow(s.get("eyebrow", "")),
        f'<h1 class="{hcls}" data-k="Page_Title">{br(s["title"])}</h1>',
        '<div class="tl-line" data-k="TL_Line" aria-hidden="true"></div>',
    ]
    for j, st in enumerate(s["steps"]):
        parts.append(
            f'<div class="tl-step" style="--k:{j}">'
            f'<div class="tl-no" data-k="TL_{j + 1}_No">{esc(st["no"])}</div>'
            f'<span class="tl-node" data-k="TL_{j + 1}_Node" aria-hidden="true"></span>'
            f'<h2 class="tl-title" data-k="TL_{j + 1}_Title">{br(st["title"])}</h2>'
            f'<p class="tl-body" data-k="TL_{j + 1}_Body">{br(st["body"])}</p>'
            '</div>'
        )
    parts.append(folio(deck, s, i, n))
    return f'<section class="slide slide--timeline timeline tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">{"".join(parts)}</section>'


def render_closing(deck: dict, s: dict, i: int, n: int) -> str:
    tone = slide_tone(s)
    size = _cover_title_class(s["title"], closing=True)
    copy = [eyebrow(s.get("eyebrow", ""))]
    main = [f'<h1 class="cover-title {size}" data-k="Hero_Title">{br(s["title"])}</h1>']
    if s.get("latin"):
        main.append(f'<div class="cover-latin" data-k="Hero_Latin">{esc(s["latin"])}</div>')
    if s.get("subtitle"):
        main.append(f'<p class="cover-sub" data-k="Hero_Subtitle">{br(s["subtitle"])}</p>')
    copy.append(f'<div class="cover-main">{"".join(main)}</div>')
    if s.get("meta"):
        copy.append(_meta_html(s["meta"]))
    return (
        f'<section class="slide slide--closing closing tone-{tone}" data-tone="{tone}" data-title="{esc(slide_aria_title(s))}">'
        f'<div class="cover-copy">{"".join(copy)}</div>'
        f'{folio(deck, s, i, n)}'
        '</section>'
    )


RENDERERS = {
    "cover": render_cover, "toc": render_toc, "section": render_section,
    "statement": render_statement, "points": render_points, "metrics": render_metrics,
    "compare": render_compare, "split": render_split, "image": render_image,
    "quote": render_quote, "table": render_table, "timeline": render_timeline,
    "closing": render_closing,
}

NOSCRIPT_CSS = """
html,body{height:auto;overflow:auto;background:#070708}
.viewport{position:static;overflow:visible}
.stage{position:static;width:auto;height:auto;transform:none;background:#070708;padding:24px 0}
.world{position:static;height:auto}
.hud{display:none!important}
.slide{position:relative;left:auto;top:auto;margin:0 auto 24px;visibility:visible!important;opacity:1!important}
"""


def build_html(deck: dict, theme: dict, base_dir: Path | None = None) -> str:
    meta = deck.get("meta", {})
    slides = deck["slides"]
    n = len(slides)
    title = clean_text(meta.get("title", "")) or "演示文稿"
    lang = meta.get("lang", "zh-CN")
    desc = one_line(meta.get("description") or meta.get("subtitle") or title)

    rendered = []
    for idx, s in enumerate(slides):
        i = idx
        kind = s["type"]
        if kind == "image":
            html = render_image(deck, s, i, n, base_dir)
        else:
            html = RENDERERS[kind](deck, s, i, n)
        # Insert accessible numbering and the separate backdrop layer.
        slide_title = slide_aria_title(s)
        html = html.replace(
            '>',
            f' id="s{i + 1}" role="group" aria-roledescription="幻灯片" aria-label="{i + 1} / {n}：{esc(slide_title)}">'
            '<div class="slide-bg" aria-hidden="true"></div>',
            1,
        )
        rendered.append(html)

    first_tone = slide_tone(slides[0])
    css = theme["_css"]
    js = theme["_js"]
    return f"""<!DOCTYPE html>
<html lang="{esc(lang)}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<meta name="color-scheme" content="dark light">
<title>{esc(title)} — {esc(theme.get("name", "SEAM"))}</title>
<meta name="description" content="{esc(desc)}">
<meta name="generator" content="SEAM Deck Builder / {esc(theme.get("id", "mono-seam"))}">
<!-- 原创主题 mono-seam。单文件交付：不加载外部字体、图标、脚本，不发网络请求；图版照片（如有）以 data URI 内嵌。 -->
<style>{css}
/* generated runtime additions */
.seg.done {{ background: var(--hud-dim); }}
</style>
<noscript><style>{NOSCRIPT_CSS}</style></noscript>
</head>
<body data-tone="{first_tone}">
<main id="deck" class="viewport" tabindex="0" aria-roledescription="演示文稿" aria-label="{esc(title)}，共 {n} 页。使用左右方向键翻页。">
<div class="stage" id="stage">
<div class="world" id="world">
{"".join(rendered)}
</div>
</div>
</main>

<div class="hud" id="hud" aria-label="演示控制">
<div class="hud-top">SEAM <span id="hud-count">01 / {n:02d}</span></div>
<div class="hud-bottom">
<div class="progress" id="hud-progress" role="progressbar" aria-label="演示进度" aria-valuemin="1" aria-valuemax="{n}" aria-valuenow="1"></div>
<button class="hud-btn" id="btn-prev" type="button" aria-label="上一页" title="上一页（←）" disabled><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" aria-hidden="true"><path d="M14.5 5.5 8 12l6.5 6.5"/></svg></button>
<button class="hud-btn" id="btn-next" type="button" aria-label="下一页" title="下一页（→）"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" aria-hidden="true"><path d="M9.5 5.5 16 12l-6.5 6.5"/></svg></button>
<button class="hud-btn" id="btn-full" type="button" aria-label="进入全屏" title="进入全屏（F）"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.6" stroke-linecap="square" aria-hidden="true"><path d="M4 9V4h5M20 9V4h-5M4 15v5h5M20 15v5h-5"/></svg></button>
</div>
</div>
<div class="sr-only" id="sr-status" aria-live="polite" aria-atomic="true"></div>
<noscript><p style="color:#fff;text-align:center;font:16px/1.6 sans-serif;padding:16px">此演示的共享元素翻页需要 JavaScript；未启用脚本时，所有页面按顺序完整显示。</p></noscript>
<script>{js}</script>
</body>
</html>
"""


def main() -> int:
    ap = argparse.ArgumentParser(description="Build a single-file SEAM HTML presentation.")
    ap.add_argument("--input", "-i", required=True, help="deck JSON path")
    ap.add_argument("--output", "-o", required=True, help="output HTML path")
    ap.add_argument("--theme", default=None, help="override theme id")
    args = ap.parse_args()
    try:
        deck, theme = load_deck(Path(args.input), args.theme)
        html = build_html(deck, theme, base_dir=Path(args.input).resolve().parent)
    except DeckError as exc:
        print(f"构建失败：{exc}", file=sys.stderr)
        return 2
    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(html, encoding="utf-8")
    print(f"[html] {out}  ({len(html.encode('utf-8')) / 1024:.1f} KB, {len(deck['slides'])} slides)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
