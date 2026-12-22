#!/usr/bin/env python3
"""Build the collection gallery (index.html) from projects.json + gallery_template.html.

Usage:
    python scripts/build_gallery.py

Adding a new work:
    1. put the single-file scene at  works/<id>/index.html
    2. put a 16:10 cover at            works/<id>/cover.webp  (1200x750 recommended)
    3. add one entry to projects.json
    4. run this script and commit both the new folder and the rebuilt index.html
"""
from __future__ import annotations

import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "projects.json"
TEMPLATE = ROOT / "scripts" / "gallery_template.html"
OUT = ROOT / "index.html"

ARROW = (
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.6" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M2.5 8h11M9 3.5 13.5 8 9 12.5"/></svg>'
)


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def render_card(idx: int, work: dict) -> str:
    wid = work["id"]
    entry = f"works/{wid}/"
    cover = f"works/{wid}/cover.webp"
    display_date = work["date"].replace("-", ".")
    title_en = (
        f'<em>{esc(work["titleEn"])}</em>' if work.get("titleEn") else ""
    )
    tags = "".join(f"<li>{esc(t)}</li>" for t in work.get("tags", []))
    return f'''      <article class="work reveal" style="--accent:{esc(work["accent"])};--i:{idx}">
        <a class="work-link" href="{esc(entry)}" aria-label="进入场景：{esc(work["title"])}">
          <figure class="work-media">
            <img src="{esc(cover)}" alt="{esc(work["kicker"])}《{esc(work["title"])}》场景预览" width="1200" height="750" decoding="async">
          </figure>
          <div class="work-body">
            <div class="work-meta">
              <p class="work-kicker">{esc(work["kicker"])}</p>
              <span class="work-date">{esc(display_date)}</span>
            </div>
            <h3 class="work-title">{esc(work["title"])}{(" " + title_en) if title_en else ""}</h3>
            <p class="work-desc">{esc(work["desc"])}</p>
            <div class="work-foot">
              <ul class="work-tags">{tags}</ul>
              <span class="work-go">进入场景 <i>{ARROW}</i></span>
            </div>
          </div>
        </a>
      </article>'''


def validate(works: list[dict]) -> list[str]:
    errors: list[str] = []
    seen: set[str] = set()
    for w in works:
        wid = w.get("id", "")
        if not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", wid):
            errors.append(f"[{wid or '?'}] id 需为小写字母/数字/短横线")
        if wid in seen:
            errors.append(f"[{wid}] id 重复")
        seen.add(wid)
        for key in ("title", "kicker", "desc", "date", "accent"):
            if not w.get(key):
                errors.append(f"[{wid}] 缺少字段 {key}")
        if not (ROOT / "works" / wid / "index.html").is_file():
            errors.append(f"[{wid}] 找不到 works/{wid}/index.html")
        if not (ROOT / "works" / wid / "cover.webp").is_file():
            errors.append(f"[{wid}] 找不到 works/{wid}/cover.webp")
    return errors


def main() -> int:
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    works: list[dict] = data["works"]
    errors = validate(works)
    if errors:
        print("构建失败：\n  " + "\n  ".join(errors), file=sys.stderr)
        return 1

    # chronological: earliest work first (01 = oldest)
    works.sort(key=lambda w: w["date"])
    cards = "\n".join(render_card(i, w) for i, w in enumerate(works))

    pages_url = data["pagesUrl"].rstrip("/") + "/"
    page = TEMPLATE.read_text(encoding="utf-8")
    for key, val in {
        "{{CARDS}}": cards,
        "{{COUNT}}": f"{len(works):02d}",
        "{{YEAR}}": str(date.today().year),
        "{{PAGES_URL}}": esc(pages_url),
        "{{REPO_URL}}": esc(f'https://github.com/{data["owner"]}/{data["repo"]}'),
    }.items():
        page = page.replace(key, val)
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", page)
    if leftover:
        print(f"模板还有未替换的占位符: {sorted(set(leftover))}", file=sys.stderr)
        return 1

    OUT.write_text(page, encoding="utf-8", newline="\n")
    print(f"已生成 {OUT.name} · {len(works)} 个场景 · {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
