#!/usr/bin/env python3
"""Prepare a photograph for the SEAM image plate layout (optional helper).

Crops to the target aspect ratio around a focal point, converts to greyscale,
downscales to a sensible pixel width and re-encodes as a compact JPEG with
metadata stripped. Needs Pillow; the builders themselves only use the standard
library and will still crop / greyscale an unprepared file at render time, but
preparing the asset keeps the single-file HTML light and the PPTX small.

Usage:
    python scripts/prep_image.py -i raw.jpg -o out/assets/plate.jpg --ratio 3:2 --width 1600
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from deck_core import IMAGE_FOCUS, IMAGE_MAX_BYTES, IMAGE_RATIOS  # noqa: E402


def main() -> int:
    ap = argparse.ArgumentParser(description="Crop, greyscale and compress an image for the SEAM image plate.")
    ap.add_argument("--input", "-i", required=True, help="source image path")
    ap.add_argument("--output", "-o", required=True, help="output JPEG path")
    ap.add_argument("--ratio", default=None, help="21:9 / 16:9 / 3:2 / 4:3 / 1:1 / 4:5 / 3:4 / 2:3 (default: keep source ratio)")
    ap.add_argument("--focus", default="center", choices=list(IMAGE_FOCUS), help="which part to keep when cropping")
    ap.add_argument("--width", type=int, default=1600, help="max output width in px (default 1600)")
    ap.add_argument("--quality", type=int, default=82, help="JPEG quality (default 82)")
    ap.add_argument("--keep-color", action="store_true", help="keep colour (the builders grey it at render time anyway)")
    args = ap.parse_args()

    if args.ratio is not None and args.ratio not in IMAGE_RATIOS:
        print(f"ratio 只能是：{', '.join(IMAGE_RATIOS)}", file=sys.stderr)
        return 2
    try:
        from PIL import Image, ImageOps
    except ImportError:
        print("未安装 Pillow，跳过预处理。直接构建也可以：构建器会在 HTML 与 PPTX 两端自动裁剪、转灰阶。\n"
              "如需先裁切 / 压缩素材，请先 pip install Pillow 再运行本脚本。", file=sys.stderr)
        return 2
    src = Path(args.input)
    if not src.is_file():
        print(f"找不到图片：{src}", file=sys.stderr)
        return 2
    try:
        im = Image.open(src)
        im = ImageOps.exif_transpose(im)
    except Exception as exc:  # Pillow raises several unrelated types
        print(f"无法读取图片：{src}（{exc}）", file=sys.stderr)
        return 2

    if args.ratio:
        target = IMAGE_RATIOS[args.ratio]
        w, h = im.size
        if w / h > target:
            nw = max(1, int(round(h * target)))
            if args.focus == "left":
                x0 = 0
            elif args.focus == "right":
                x0 = w - nw
            else:
                x0 = (w - nw) // 2
            im = im.crop((x0, 0, x0 + nw, h))
        elif w / h < target:
            nh = max(1, int(round(w / target)))
            if args.focus == "top":
                y0 = 0
            elif args.focus == "bottom":
                y0 = h - nh
            else:
                y0 = (h - nh) // 2
            im = im.crop((0, y0, w, y0 + nh))

    if not args.keep_color:
        im = im.convert("L")
    if im.width > args.width:
        nh = max(1, int(round(im.height * args.width / im.width)))
        im = im.resize((args.width, nh), Image.LANCZOS)

    out = Path(args.output)
    out.parent.mkdir(parents=True, exist_ok=True)
    im.save(out, "JPEG", quality=args.quality, optimize=True, progressive=True)
    size = out.stat().st_size
    note = "（保留彩色；构建时仍会转灰阶）" if args.keep_color else ""
    print(f"[image] {out}  {im.width}×{im.height}  {size / 1024:.1f} KB{note}")
    if size > IMAGE_MAX_BYTES:
        print(f"警告：超过单张上限 {IMAGE_MAX_BYTES // 1024} KB，请降低 --width 或 --quality 后重试。", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
