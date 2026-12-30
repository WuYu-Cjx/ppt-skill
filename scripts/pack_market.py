#!/usr/bin/env python3
"""Package the skill for two marketplaces in one run.

- WorkBuddy open platform (open.workbuddy.cn): ships SKILL.md as-is.
- SkillHub (skillhub.cn): rewrites SKILL.md frontmatter into SkillHub's own
  required field set (slug / displayName / tags / license), keeping the body.

Usage:
    python scripts/pack_market.py                     # write into ../dist
    python scripts/pack_market.py --outdir out        # custom output folder
Exit code 0 = both archives written and under the 3 MB budget.
"""
from __future__ import annotations

import argparse
import re
import sys
import zipfile
from pathlib import Path

from check_size import BUDGET, ROOT, human, iter_files

SKILLHUB_SLUG = "seam-ppt-skill"
SKILLHUB_TAGS = ["presentation", "slides", "pptx", "html", "design", "office"]


def split_skill_md(text: str) -> tuple[dict[str, str], str]:
    m = re.match(r"^---\n(.*?)\n---\n(.*)$", text, re.S)
    if not m:
        raise SystemExit("SKILL.md 缺少 YAML frontmatter，无法生成市场包。")
    fm_text, body = m.group(1), m.group(2)
    fields: dict[str, str] = {}
    for line in fm_text.splitlines():
        km = re.match(r"^([A-Za-z_]+):\s*(.*)$", line)
        if km:
            fields[km.group(1)] = km.group(2).strip().strip('"')
    return fields, body


def skillhub_skill_md(fields: dict[str, str], body: str) -> str:
    def q(v: str) -> str:
        return '"' + v.replace('"', "\\\"") + '"'

    lines = [
        "---",
        f"name: {q(fields.get('name', 'ppt-skill'))}",
        f"slug: {q(SKILLHUB_SLUG)}",
        f"displayName: {q(fields.get('display_name', '隙光 SEAM · 演示文稿技能'))}",
        f"description: {q(fields.get('description_zh') or fields.get('description', ''))}",
        f"version: {q(fields.get('version', '1.0.0'))}",
        "tags: [" + ", ".join(q(t) for t in SKILLHUB_TAGS) + "]",
        f"license: {q('MIT')}",
        "---",
        "",
    ]
    return "\n".join(lines) + body


def write_zip(out: Path, files: list[Path], override: dict[str, str] | None = None) -> int:
    out.parent.mkdir(parents=True, exist_ok=True)
    prefix = ROOT.name
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for p in files:
            rel = p.relative_to(ROOT).as_posix()
            arcname = f"{prefix}/{rel}"
            if override and rel in override:
                zf.writestr(arcname, override[rel].encode("utf-8"))
            else:
                zf.write(p, arcname)
    return out.stat().st_size


def main() -> int:
    ap = argparse.ArgumentParser(description="Build WorkBuddy and SkillHub packages.")
    ap.add_argument("--outdir", default=str(ROOT.parent / "dist"), help="output folder for the zips")
    args = ap.parse_args()

    outdir = Path(args.outdir)
    files = iter_files(ROOT)
    if not files:
        print("没有找到可打包的文件。", file=sys.stderr)
        return 2

    unzipped = sum(p.stat().st_size for p in files)
    skill_md = (ROOT / "SKILL.md").read_text(encoding="utf-8")
    fields, body = split_skill_md(skill_md)

    wb_zip = outdir / "ppt-skill.zip"
    wb_size = write_zip(wb_zip, files)

    sh_zip = outdir / "ppt-skill-skillhub.zip"
    sh_size = write_zip(sh_zip, files, override={"SKILL.md": skillhub_skill_md(fields, body)})

    print(f"源目录：{ROOT}（{len(files)} 个文件，解压 {human(unzipped)}）")
    for label, path, size in [
        ("WorkBuddy", wb_zip, wb_size),
        ("SkillHub ", sh_zip, sh_size),
    ]:
        print(f"  {label}  {path}  {human(size)}")
    print(f"预算上限：{human(BUDGET)}")

    # sanity: read the archives back
    for path, expected_slug in [(wb_zip, None), (sh_zip, SKILLHUB_SLUG)]:
        with zipfile.ZipFile(path) as zf:
            names = zf.namelist()
            if not any(n.endswith("SKILL.md") for n in names):
                print(f"{path.name} 缺少 SKILL.md", file=sys.stderr)
                return 2
            if expected_slug:
                head = zf.read(f"{ROOT.name}/SKILL.md").decode("utf-8")
                if f"slug: \"{expected_slug}\"" not in head:
                    print(f"{path.name} 的 SkillHub frontmatter 写入失败", file=sys.stderr)
                    return 2

    ok = unzipped < BUDGET and wb_size < BUDGET and sh_size < BUDGET
    print("结论：" + ("通过。" if ok else "超出预算，请先删减内容再打包。"))
    return 0 if ok else 2


if __name__ == "__main__":
    raise SystemExit(main())
