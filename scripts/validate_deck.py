#!/usr/bin/env python3
"""Validate a SEAM deck JSON without building anything.

Usage:
    python scripts/validate_deck.py -i deck.json [--theme mono-seam] [--json]
Exit code 0 = valid, 2 = invalid or unreadable.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from deck_core import DeckError, load_deck, slide_aria_title, slide_tone


def _summary(deck: dict) -> str:
    slides = deck.get("slides", [])
    rows = []
    for i, s in enumerate(slides, start=1):
        kind = s.get("type", "?")
        tone = slide_tone(s)
        name = slide_aria_title(s)
        rows.append(f"  {i:02d}  {kind:<9} {tone:<5} {name}")
    head = f"✓ 校验通过：{len(slides)} 页，主题「{deck.get('theme', 'mono-seam')}」"
    return head + "\n" + "\n".join(rows)


def main() -> int:
    ap = argparse.ArgumentParser(description="Validate a deck JSON for the SEAM presentation skill.")
    ap.add_argument("--input", "-i", required=True, help="deck JSON path")
    ap.add_argument("--theme", default=None, help="override theme id")
    ap.add_argument("--json", action="store_true", help="also print the parsed deck as JSON")
    args = ap.parse_args()

    try:
        deck, _theme = load_deck(Path(args.input), args.theme)
    except DeckError as exc:
        print(f"✗ {exc}", file=sys.stderr)
        return 2

    print(_summary(deck))
    if args.json:
        print(json.dumps(deck, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
