#!/usr/bin/env python3
"""Measure the skill package against the 3 MB budget (zipped AND unzipped).

The budget counts every deliverable file inside the skill folder. Caches,
QA renders and editor leftovers are never packaged.

Usage:
    python scripts/check_size.py            # measure only
    python scripts/check_size.py --zip out/ppt-skill.zip   # also write the archive
Exit code 0 = under budget, 2 = over budget.
"""
from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BUDGET = 3 * 1024 * 1024  # 3 MB, applies to the archive and to the unzipped tree
IGNORED_DIRS = {"__pycache__", "qa", "dist", ".git", ".pytest_cache"}
IGNORED_NAMES = {".DS_Store", "Thumbs.db", "desktop.ini"}
IGNORED_SUFFIXES = {".pyc", ".pyo", ".tmp", ".log"}


def iter_files(root: Path) -> list[Path]:
    files: list[Path] = []
    for path in sorted(root.rglob("*")):
        if not path.is_file():
            continue
        rel = path.relative_to(root)
        if any(part in IGNORED_DIRS for part in rel.parts):
            continue
        if path.name in IGNORED_NAMES or path.suffix.lower() in IGNORED_SUFFIXES:
            continue
        files.append(path)
    return files


def human(n: int) -> str:
    if n < 1024:
        return f"{n} B"
    if n < 1024 * 1024:
        return f"{n / 1024:.1f} KB"
    return f"{n / (1024 * 1024):.2f} MB"


def main() -> int:
    ap = argparse.ArgumentParser(description="Check the SEAM skill against the 3 MB budget.")
    ap.add_argument("--zip", dest="zip_path", default=None, help="write the package archive here")
    ap.add_argument("--budget-mb", type=float, default=3.0, help="budget in MB (default 3)")
    args = ap.parse_args()

    files = iter_files(ROOT)
    if not files:
        print("没有找到可打包的文件。", file=sys.stderr)
        return 2

    unzipped = sum(p.stat().st_size for p in files)
    prefix = ROOT.name
    if args.zip_path:
        out = Path(args.zip_path)
        out.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for p in files:
                zf.write(p, f"{prefix}/{p.relative_to(ROOT).as_posix()}")
        zipped = out.stat().st_size
    else:
        import io

        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
            for p in files:
                zf.write(p, f"{prefix}/{p.relative_to(ROOT).as_posix()}")
        zipped = len(buf.getvalue())

    budget = int(args.budget_mb * 1024 * 1024)
    by_folder: dict[str, int] = {}
    for p in files:
        top = p.relative_to(ROOT).parts[0] if len(p.relative_to(ROOT).parts) > 1 else "(root)"
        by_folder[top] = by_folder.get(top, 0) + p.stat().st_size

    print(f"技能目录：{ROOT}（{len(files)} 个文件）")
    for name, size in sorted(by_folder.items(), key=lambda kv: -kv[1]):
        print(f"  {name:<12} {human(size)}")
    print(f"解压大小：{human(unzipped)}")
    print(f"压缩大小：{human(zipped)}")
    print(f"预算上限：{human(budget)}（压缩与解压后都必须低于此值）")
    if args.zip_path:
        print(f"已写出：{Path(args.zip_path).resolve()}")
    ok = unzipped < budget and zipped < budget
    print("结论：" + ("通过。" if ok else "超出预算，请先删减内容再打包。"))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
