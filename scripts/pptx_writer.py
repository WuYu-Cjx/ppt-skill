#!/usr/bin/env python3
"""Minimal, dependency-free Office Open XML (.pptx) writer for the SEAM theme.

Only the parts required by this theme are implemented: solid / gradient
rectangles, straight rules, text boxes, embedded pictures (for the image plate
layout) and native Morph transitions. The package structure follows ECMA-376;
no third-party template is bundled.
"""
from __future__ import annotations

import datetime as _dt
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape, quoteattr

A = "http://schemas.openxmlformats.org/drawingml/2006/main"
P = "http://schemas.openxmlformats.org/presentationml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
MC = "http://schemas.openxmlformats.org/markup-compatibility/2006"
P14 = "http://schemas.microsoft.com/office/powerpoint/2010/main"
P159 = "http://schemas.microsoft.com/office/powerpoint/2015/09/main"
PKG_REL = "http://schemas.openxmlformats.org/package/2006/relationships"
CT = "http://schemas.openxmlformats.org/package/2006/content-types"

REL_OFFICE_DOC = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument"
REL_SLIDE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slide"
REL_SLIDE_MASTER = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideMaster"
REL_SLIDE_LAYOUT = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/slideLayout"
REL_THEME = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/theme"
REL_PRES_PROPS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/presProps"
REL_VIEW_PROPS = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/viewProps"
REL_TABLE_STYLES = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/tableStyles"
REL_IMAGE = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/image"
REL_CORE = "http://schemas.openxmlformats.org/package/2006/relationships/metadata/core-properties"
REL_APP = "http://schemas.openxmlformats.org/officeDocument/2006/relationships/extended-properties"

EMU_PER_PT = 12700
PX_TO_PT = 0.6
PX_TO_EMU = 7620


def emu(px: float) -> int:
    return int(round(px * PX_TO_EMU))


def esc(value) -> str:
    return escape(str(value), {'"': "&quot;"})


def clean(value) -> str:
    s = str(value).replace("\r\n", "\n").replace("\r", "\n")
    return "".join(ch for ch in s if ch in "\n\t" or ord(ch) >= 32)


def _solid(hex_color: str, alpha: int | None = None) -> str:
    h = hex_color.lstrip("#").upper()
    if alpha is not None and alpha < 100000:
        return f'<a:solidFill><a:srgbClr val="{h}"><a:alpha val="{max(0, alpha)}"/></a:srgbClr></a:solidFill>'
    return f'<a:solidFill><a:srgbClr val="{h}"/></a:solidFill>'


def _gradient(stops, angle: int = 5400000) -> str:
    gs = "".join(f'<a:gs pos="{int(round(pos * 1000))}"><a:srgbClr val="{c.lstrip("#").upper()}"/></a:gs>' for pos, c in stops)
    return f'<a:gradFill rotWithShape="1"><a:gsLst>{gs}</a:gsLst><a:lin ang="{angle}" scaled="0"/></a:gradFill>'


class SlideBuilder:
    """Accumulates shapes for one 1600 × 900 px slide."""

    def __init__(self, background: str, theme: dict, *, transition_ms: int = 700, first: bool = False):
        self.bg = background.lstrip("#").upper()
        self.fonts = theme["typography"]["pptx"]
        self.transition_ms = transition_ms
        self.first = first
        self.shapes: list[str] = []
        self.images: list[tuple[str, str, bytes]] = []
        self._id = 2
        self.rect("BG_Backdrop", 0, 0, 1600, 900, fill=self.bg)

    # -- primitives ---------------------------------------------------------
    def _next(self) -> int:
        i = self._id
        self._id += 1
        return i

    @staticmethod
    def _morph_name(name: str) -> str:
        # Morph pairs objects explicitly when both carry the same !!name.
        return name if name.startswith("!!") else "!!" + name

    def rect(self, name: str, x: float, y: float, w: float, h: float, *,
             fill: str | None = None, alpha: int | None = None,
             gradient=None, line: tuple[str, int | None, float] | None = None,
             geom: str = "rect") -> None:
        sid = self._next()
        if gradient:
            fill_xml = _gradient(gradient)
        elif fill:
            fill_xml = _solid(fill, alpha)
        else:
            fill_xml = "<a:noFill/>"
        if line:
            lc, la, lw = line
            ln = f'<a:ln w="{max(1, int(round(lw * 12700)))}">{_solid(lc, la)}<a:prstDash val="solid"/></a:ln>'
        else:
            ln = '<a:ln><a:noFill/></a:ln>'
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name={quoteattr(self._morph_name(name))}/><p:cNvSpPr/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{max(1, emu(w))}" cy="{max(1, emu(h))}"/></a:xfrm>'
            f'<a:prstGeom prst="{geom}"><a:avLst/></a:prstGeom>{fill_xml}{ln}</p:spPr>'
            f'<p:txBody><a:bodyPr rtlCol="0" anchor="ctr"/><a:lstStyle/><a:p/></p:txBody></p:sp>'
        )

    def hline(self, name: str, x: float, y: float, w: float, color: str, alpha: int | None = None, width_px: float = 1.0) -> None:
        self.rect(name, x, y, w, max(0.8, width_px), fill=color, alpha=alpha)

    def vline(self, name: str, x: float, y: float, h: float, color: str, alpha: int | None = None, width_px: float = 1.0) -> None:
        self.rect(name, x, y, max(0.8, width_px), h, fill=color, alpha=alpha)

    def text(self, name: str, x: float, y: float, w: float, h: float, content: str, *,
             size: float, color: str, font: str = "sans", bold: bool = False, italic: bool = False,
             align: str = "l", line_height: float = 1.3, tracking: float = 0.0,
             anchor: str = "t", wrap: bool = True, space_before: float = 0.0,
             alpha: int | None = None, rotation: float = 0.0) -> None:
        sid = self._next()
        latin, ea, cs = (self.fonts["latin_sans"], self.fonts["ea_sans"], self.fonts["latin_sans"])
        if font == "mono":
            latin, ea, cs = self.fonts["latin_mono"], self.fonts["ea_mono"], self.fonts["latin_mono"]
        elif font == "serif":
            latin, ea, cs = self.fonts["latin_serif"], self.fonts["ea_serif"], self.fonts["latin_serif"]
        sz = int(round(size * PX_TO_PT * 100))
        spc = int(round(tracking * size * PX_TO_PT * 100))
        algn = {"l": "l", "r": "r", "c": "ctr", "ctr": "ctr"}.get(align, "l")
        anchor_attr = {"t": "t", "ctr": "ctr", "b": "b"}.get(anchor, "t")
        wrap_attr = "square" if wrap else "none"
        rpr_attrs = [f'lang="zh-CN"', 'altLang="en-US"', f'sz="{sz}"']
        if bold:
            rpr_attrs.append('b="1"')
        if italic:
            rpr_attrs.append('i="1"')
        if spc:
            rpr_attrs.append(f'spc="{spc}"')
        rpr_attrs.append('dirty="0"')
        rpr = (
            f'<a:rPr {" ".join(rpr_attrs)}>{_solid(color, alpha)}'
            f'<a:latin typeface={quoteattr(latin)}/><a:ea typeface={quoteattr(ea)}/><a:cs typeface={quoteattr(cs)}/></a:rPr>'
        )
        paras = []
        lines = clean(content).split("\n")
        # PowerPoint's percentage leading is relative to the font's single-line
        # box (about 1.23em for the CJK sans stack), while the theme expresses
        # line-height as a CSS em ratio. Convert so both outputs match.
        single = 1.232 if font == "sans" else (1.18 if font == "serif" else 1.2)
        ln_pct = max(60000, int(round(line_height / single * 100000)))
        for idx, line in enumerate(lines):
            bef = int(round(space_before * 100)) if idx == 0 else 0
            ppr = (
                f'<a:pPr algn="{algn}" marL="0" indent="0">'
                f'<a:lnSpc><a:spcPct val="{ln_pct}"/></a:lnSpc>'
                f'<a:spcBef><a:spcPts val="{bef}"/></a:spcBef>'
                f'<a:spcAft><a:spcPts val="0"/></a:spcAft></a:pPr>'
            )
            if line:
                run = f'<a:r>{rpr}<a:t xml:space="preserve">{esc(line)}</a:t></a:r>'
            else:
                run = ""
            end = f'<a:endParaRPr lang="zh-CN" altLang="en-US" sz="{sz}"/>'
            paras.append(f'<a:p>{ppr}{run}{end}</a:p>')
        self.shapes.append(
            f'<p:sp><p:nvSpPr><p:cNvPr id="{sid}" name={quoteattr(self._morph_name(name))}/><p:cNvSpPr txBox="1"/><p:nvPr/></p:nvSpPr>'
            f'<p:spPr><a:xfrm{(" rot=\"%d\"" % int(round(rotation * 60000))) if rotation else ""}><a:off x="{emu(x)}" y="{emu(y)}"/><a:ext cx="{max(1, emu(w))}" cy="{max(1, emu(h))}"/></a:xfrm>'
            '<a:prstGeom prst="rect"><a:avLst/></a:prstGeom><a:noFill/><a:ln><a:noFill/></a:ln></p:spPr>'
            f'<p:txBody><a:bodyPr wrap="{wrap_attr}" lIns="0" tIns="0" rIns="0" bIns="0" anchor="{anchor_attr}" anchorCtr="0"><a:noAutofit/></a:bodyPr>'
            f'<a:lstStyle/>{"".join(paras)}</p:txBody></p:sp>'
        )

    def picture(self, name: str, x: float, y: float, w: float, h: float, data: bytes, ext: str, *,
                crop: tuple[float, float, float, float] = (0.0, 0.0, 0.0, 0.0),
                gray: bool = True, line: tuple[str, int | None, float] | None = None) -> None:
        """Embed a PNG/JPEG cropped via a:srcRect (fractions of the source) and rendered grayscale."""
        sid = self._next()
        rid = f"rId{len(self.images) + 2}"  # rId1 is the slide layout
        self.images.append((rid, ext, data))
        l, t, r, b = (max(0, min(99999, int(round(v * 100000)))) for v in crop)
        src = f'<a:srcRect l="{l}" t="{t}" r="{r}" b="{b}"/>' if any((l, t, r, b)) else ""
        blip = f'<a:blip r:embed="{rid}">{"<a:grayscl/>" if gray else ""}</a:blip>'
        if line:
            lc, la, lw = line
            ln = f'<a:ln w="{max(1, int(round(lw * 12700)))}">{_solid(lc, la)}<a:prstDash val="solid"/></a:ln>'
        else:
            ln = "<a:ln><a:noFill/></a:ln>"
        self.shapes.append(
            f'<p:pic><p:nvPicPr><p:cNvPr id="{sid}" name={quoteattr(self._morph_name(name))}/>'
            '<p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
            f'<p:blipFill>{blip}{src}<a:stretch><a:fillRect/></a:stretch></p:blipFill>'
            f'<p:spPr><a:xfrm><a:off x="{emu(x)}" y="{emu(y)}"/>'
            f'<a:ext cx="{max(1, emu(w))}" cy="{max(1, emu(h))}"/></a:xfrm>'
            f'<a:prstGeom prst="rect"><a:avLst/></a:prstGeom>{ln}</p:spPr></p:pic>'
        )

    # -- transition / serialisation ----------------------------------------
    def _transition_xml(self) -> str:
        if self.first or not self.transition_ms:
            return ""
        ms = int(self.transition_ms)
        return (
            f'<mc:AlternateContent xmlns:mc="{MC}">'
            f'<mc:Choice xmlns:p14="{P14}" xmlns:p159="{P159}" Requires="p14 p159">'
            f'<p:transition spd="med" p14:dur="{ms}" advClick="1"><p159:morph option="byObject"/></p:transition>'
            f'</mc:Choice><mc:Fallback>'
            f'<p:transition spd="med" advClick="1"><p:fade/></p:transition>'
            f'</mc:Fallback></mc:AlternateContent>'
        )

    def to_xml(self) -> str:
        return (
            '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
            f'<p:sld xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}" xmlns:mc="{MC}">'
            '<p:cSld><p:spTree>'
            '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
            '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
            f'{"".join(self.shapes)}'
            '</p:spTree></p:cSld>'
            '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr>'
            f'{self._transition_xml()}'
            '</p:sld>'
        )


# --------------------------------------------------------------------------
# Package-level XML
# --------------------------------------------------------------------------

def _rels(items: list[tuple[str, str, str]]) -> str:
    body = "".join(f'<Relationship Id="{i}" Type="{t}" Target="{target}"/>' for i, t, target in items)
    return f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n<Relationships xmlns="{PKG_REL}">{body}</Relationships>'


def _content_types(slide_count: int, image_exts: list[str] | None = None) -> str:
    slide_over = "".join(
        f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>'
        for i in range(1, slide_count + 1)
    )
    media = "".join(
        f'<Default Extension="{e}" ContentType="{"image/jpeg" if e in ("jpeg", "jpg") else "image/png"}"/>'
        for e in (image_exts or [])
    )
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<Types xmlns="{CT}">'
        '<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>'
        '<Default Extension="xml" ContentType="application/xml"/>'
        f'{media}'
        '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>'
        '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>'
        '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>'
        '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>'
        '<Override PartName="/ppt/presProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presProps+xml"/>'
        '<Override PartName="/ppt/viewProps.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.viewProps+xml"/>'
        '<Override PartName="/ppt/tableStyles.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.tableStyles+xml"/>'
        '<Override PartName="/docProps/core.xml" ContentType="application/vnd.openxmlformats-package.core-properties+xml"/>'
        '<Override PartName="/docProps/app.xml" ContentType="application/vnd.openxmlformats-officedocument.extended-properties+xml"/>'
        f'{slide_over}'
        '</Types>'
    )


def _presentation_xml(slide_count: int) -> str:
    ids = "".join(f'<p:sldId id="{255 + i}" r:id="rId{i + 1}"/>' for i in range(1, slide_count + 1))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:presentation xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}" saveSubsetFonts="1">'
        '<p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
        f'<p:sldIdLst>{ids}</p:sldIdLst>'
        '<p:sldSz cx="12192000" cy="6858000" type="screen16x9"/>'
        '<p:notesSz cx="6858000" cy="9144000"/>'
        '<p:defaultTextStyle><a:defPPr><a:defRPr lang="zh-CN"/></a:defPPr>'
        '<a:lvl1pPr marL="0" indent="0"><a:defRPr sz="1800" kern="1200">'
        '<a:solidFill><a:srgbClr val="0B0B0C"/></a:solidFill>'
        '<a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:defRPr></a:lvl1pPr>'
        '</p:defaultTextStyle></p:presentation>'
    )


EMPTY_TREE = (
    '<p:spTree><p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr>'
    '<p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr></p:spTree>'
)


def _master_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldMaster xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}">'
        '<p:cSld name="SEAM Master"><p:bg><p:bgPr><a:solidFill><a:srgbClr val="0B0B0C"/></a:solidFill><a:effectLst/></p:bgPr></p:bg>'
        f'{EMPTY_TREE}</p:cSld>'
        '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
        '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst>'
        '<p:txStyles>'
        '<p:titleStyle><a:lvl1pPr algn="l" marL="0" indent="0"><a:defRPr sz="4400" kern="1200"><a:solidFill><a:srgbClr val="0B0B0C"/></a:solidFill><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:defRPr></a:lvl1pPr></p:titleStyle>'
        '<p:bodyStyle><a:lvl1pPr algn="l" marL="0" indent="0"><a:defRPr sz="1800" kern="1200"><a:solidFill><a:srgbClr val="0B0B0C"/></a:solidFill><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:defRPr></a:lvl1pPr></p:bodyStyle>'
        '<p:otherStyle><a:defPPr><a:defRPr lang="zh-CN"/></a:defPPr><a:lvl1pPr marL="0" indent="0"><a:defRPr sz="1800" kern="1200"><a:solidFill><a:srgbClr val="0B0B0C"/></a:solidFill><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:defRPr></a:lvl1pPr></p:otherStyle>'
        '</p:txStyles></p:sldMaster>'
    )


def _layout_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:sldLayout xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}" type="blank" preserve="1">'
        f'<p:cSld name="SEAM Blank">{EMPTY_TREE}</p:cSld>'
        '<p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>'
    )


def _theme_xml() -> str:
    accents = ["5A5A5F", "8B8B90", "A8A8AD", "D9D9DC", "141416", "FFFFFF"]
    accent_xml = "".join(f'<a:accent{i}><a:srgbClr val="{c}"/></a:accent{i}>' for i, c in enumerate(accents, start=1))
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<a:theme xmlns:a="{A}" name="SEAM Mono">'
        '<a:themeElements>'
        '<a:clrScheme name="SEAM Mono">'
        '<a:dk1><a:srgbClr val="0B0B0C"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1>'
        '<a:dk2><a:srgbClr val="232326"/></a:dk2><a:lt2><a:srgbClr val="F3F3F1"/></a:lt2>'
        f'{accent_xml}'
        '<a:hlink><a:srgbClr val="0B0B0C"/></a:hlink><a:folHlink><a:srgbClr val="5A5A5F"/></a:folHlink>'
        '</a:clrScheme>'
        '<a:fontScheme name="SEAM System">'
        '<a:majorFont><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:majorFont>'
        '<a:minorFont><a:latin typeface="Arial"/><a:ea typeface="Microsoft YaHei"/><a:cs typeface="Arial"/></a:minorFont>'
        '</a:fontScheme>'
        '<a:fmtScheme name="SEAM Flat">'
        '<a:fillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:fillStyleLst>'
        '<a:lnStyleLst><a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="19050"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln><a:ln w="28575"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln></a:lnStyleLst>'
        '<a:effectStyleLst><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle><a:effectStyle><a:effectLst/></a:effectStyle></a:effectStyleLst>'
        '<a:bgFillStyleLst><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:bgFillStyleLst>'
        '</a:fmtScheme>'
        '</a:themeElements><a:objectDefaults/><a:extraClrSchemeLst/></a:theme>'
    )


def _pres_props_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:presentationPr xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}">'
        '<p:showPr showNarration="1" useTimings="1"><p:present/></p:showPr></p:presentationPr>'
    )


def _view_props_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<p:viewPr xmlns:a="{A}" xmlns:r="{R}" xmlns:p="{P}" lastView="sldView">'
        '<p:normalViewPr><p:restoredLeft sz="15620"/><p:restoredTop sz="94660"/></p:normalViewPr>'
        '<p:slideViewPr><p:cSldViewPr snapToGrid="0" snapToObjects="1"><p:cViewPr varScale="1"><p:scale><a:sx n="100" d="100"/><a:sy n="100" d="100"/></p:scale><p:origin x="0" y="0"/></p:cViewPr></p:cSldViewPr></p:slideViewPr>'
        '<p:gridSpacing cx="76200" cy="76200"/></p:viewPr>'
    )


def _table_styles_xml() -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        f'<a:tblStyleLst xmlns:a="{A}" def="{{5C22544A-7EE6-4342-B048-85BDC9FD1C3A}}"/>'
    )


def _core_xml(title: str, subject: str, author: str, keywords: str, description: str) -> str:
    now = _dt.datetime.now(_dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<cp:coreProperties xmlns:cp="http://schemas.openxmlformats.org/package/2006/metadata/core-properties" '
        'xmlns:dc="http://purl.org/dc/elements/1.1/" xmlns:dcterms="http://purl.org/dc/terms/" '
        'xmlns:dcmitype="http://purl.org/dc/dcmitype/" xmlns:xsi="http://www.w3.org/2001/XMLSchema-instance">'
        f'<dc:title>{esc(title)}</dc:title><dc:subject>{esc(subject)}</dc:subject>'
        f'<dc:creator>{esc(author)}</dc:creator><cp:keywords>{esc(keywords)}</cp:keywords>'
        f'<dc:description>{esc(description)}</dc:description><cp:lastModifiedBy>{esc(author)}</cp:lastModifiedBy>'
        f'<dcterms:created xsi:type="dcterms:W3CDTF">{now}</dcterms:created>'
        f'<dcterms:modified xsi:type="dcterms:W3CDTF">{now}</dcterms:modified>'
        '</cp:coreProperties>'
    )


def _app_xml(slide_count: int) -> str:
    return (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>\n'
        '<Properties xmlns="http://schemas.openxmlformats.org/officeDocument/2006/extended-properties" '
        'xmlns:vt="http://schemas.openxmlformats.org/officeDocument/2006/docPropsVTypes">'
        '<Application>SEAM Deck Builder</Application><PresentationFormat>Widescreen</PresentationFormat>'
        f'<Slides>{slide_count}</Slides><Notes>0</Notes><HiddenSlides>0</HiddenSlides><MMClips>0</MMClips>'
        '<ScaleCrop>false</ScaleCrop><HeadingPairs><vt:vector size="2" baseType="variant">'
        '<vt:variant><vt:lpstr>Theme</vt:lpstr></vt:variant><vt:variant><vt:i4>1</vt:i4></vt:variant>'
        '</vt:vector></HeadingPairs><TitlesOfParts><vt:vector size="1" baseType="lpstr"><vt:lpstr>SEAM</vt:lpstr></vt:vector></TitlesOfParts>'
        '<Company></Company><LinksUpToDate>false</LinksUpToDate><SharedDoc>false</SharedDoc>'
        '<HyperlinksChanged>false</HyperlinksChanged><AppVersion>16.0000</AppVersion></Properties>'
    )


class PptxPackage:
    """Writes a complete .pptx from slide builders."""

    def __init__(self, slides: list[SlideBuilder], meta: dict, theme: dict):
        self.slides = slides
        self.meta = meta
        self.theme = theme

    def write(self, path: Path) -> None:
        n = len(self.slides)
        path.parent.mkdir(parents=True, exist_ok=True)
        pres_rels = [("rId1", REL_SLIDE_MASTER, "slideMasters/slideMaster1.xml")]
        for i in range(1, n + 1):
            pres_rels.append((f"rId{i + 1}", REL_SLIDE, f"slides/slide{i}.xml"))
        pres_rels += [
            (f"rId{n + 2}", REL_PRES_PROPS, "presProps.xml"),
            (f"rId{n + 3}", REL_VIEW_PROPS, "viewProps.xml"),
            (f"rId{n + 4}", REL_THEME, "theme/theme1.xml"),
            (f"rId{n + 5}", REL_TABLE_STYLES, "tableStyles.xml"),
        ]
        root_rels = [
            ("rId1", REL_OFFICE_DOC, "ppt/presentation.xml"),
            ("rId2", REL_CORE, "docProps/core.xml"),
            ("rId3", REL_APP, "docProps/app.xml"),
        ]
        title = self.meta.get("title", "SEAM")
        subject = self.meta.get("subtitle", "")
        author = self.meta.get("author", "SEAM Theme")
        keywords = "SEAM, 隙光, monochrome, presentation, original theme"
        desc = self.meta.get("description", subject)
        with zipfile.ZipFile(path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            image_exts = sorted({ext for slide in self.slides for (_rid, ext, _data) in slide.images})
            files: dict[str, str | bytes] = {
                "[Content_Types].xml": _content_types(n, image_exts),
                "_rels/.rels": _rels(root_rels),
                "docProps/app.xml": _app_xml(n),
                "docProps/core.xml": _core_xml(title, subject, author, keywords, desc),
                "ppt/presentation.xml": _presentation_xml(n),
                "ppt/_rels/presentation.xml.rels": _rels(pres_rels),
                "ppt/presProps.xml": _pres_props_xml(),
                "ppt/viewProps.xml": _view_props_xml(),
                "ppt/tableStyles.xml": _table_styles_xml(),
                "ppt/theme/theme1.xml": _theme_xml(),
                "ppt/slideMasters/slideMaster1.xml": _master_xml(),
                "ppt/slideMasters/_rels/slideMaster1.xml.rels": _rels([
                    ("rId1", REL_SLIDE_LAYOUT, "../slideLayouts/slideLayout1.xml"),
                    ("rId2", REL_THEME, "../theme/theme1.xml"),
                ]),
                "ppt/slideLayouts/slideLayout1.xml": _layout_xml(),
                "ppt/slideLayouts/_rels/slideLayout1.xml.rels": _rels([
                    ("rId1", REL_SLIDE_MASTER, "../slideMasters/slideMaster1.xml"),
                ]),
            }
            for i, slide in enumerate(self.slides, start=1):
                files[f"ppt/slides/slide{i}.xml"] = slide.to_xml()
                rels = [("rId1", REL_SLIDE_LAYOUT, "../slideLayouts/slideLayout1.xml")]
                for j, (rid, ext, data) in enumerate(slide.images, start=1):
                    media = f"slide{i}_img{j}.{ext}"
                    files[f"ppt/media/{media}"] = data
                    rels.append((rid, REL_IMAGE, f"../media/{media}"))
                files[f"ppt/slides/_rels/slide{i}.xml.rels"] = _rels(rels)
            for name, data in files.items():
                payload = data.encode("utf-8") if isinstance(data, str) else data
                z.writestr(name, payload)
