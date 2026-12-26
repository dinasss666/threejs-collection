#!/usr/bin/env python3
"""Build the live thumbnail wall (index.html) from projects.json + gallery_template.html.

Every tile embeds the real scene (works/<id>/index.html) in an <iframe>, hides its
own HUD inside the frame and gently orbits the camera, so all works run live and
independently on one page.

Usage:
    python scripts/build_gallery.py

Adding a new work:
    1. put the single-file scene at  works/<id>/index.html
    2. put a 16:10 cover at            works/<id>/cover.webp  (1200x750 recommended)
    3. add one entry to projects.json  (optionally add its "hide" selector below)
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
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.7" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M4.5 11.5 11.5 4.5M5.5 4.5h6v6"/></svg>'
)

# CSS selectors that hide each scene's own HUD inside the live thumbnail.
# (Each work keeps its untouched original index.html; we only inject this style at runtime.)
HIDE_SELECTORS = {
    "the-other-garden": "header,main.title,footer,.guide",
    "nutcracker-vienna": "#exhibit > header,#exhibit > footer,#status,#markers",
    "howls-moving-castle": ".hud",
    "alice-heart-castle": "#brand,#controls,#tools,#hints,#dots",
    "wolf-castle": "#ui,#loading,#toast",
    "wednesday-ophelia-attic": "#ui,#loading,#graphicsRecovery,#activityHint",
}

# Optional selector that must exist inside the iframe before the tile is revealed.
# Used by scenes that build their canvas / finish warming up asynchronously.
READY_SELECTORS = {
    "wednesday-ophelia-attic": "body.ready",
}


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def render_tile(idx: int, work: dict) -> str:
    wid = work["id"]
    entry = f"works/{wid}/"
    cover = f"works/{wid}/cover.webp"
    hide = HIDE_SELECTORS.get(wid, "")
    ready = READY_SELECTORS.get(wid, "")
    title_full = f'{work["title"]} · {work["kicker"]}'
    return f'''      <a class="tile" href="{esc(entry)}" target="_blank" rel="noopener"
         style="--accent:{esc(work["accent"])}" data-id="{esc(wid)}" data-hide="{esc(hide)}" data-ready-selector="{esc(ready)}"
         aria-label="进入场景：{esc(title_full)}">
        <img class="poster" src="{esc(cover)}" alt="" width="1200" height="750" decoding="async">
        <iframe src="{esc(entry)}index.html" title="{esc(title_full)}（实时预览）"
                loading="lazy" scrolling="no" tabindex="-1" aria-hidden="true"></iframe>
        <div class="tile-cap">
          <span class="tile-no">{idx + 1:02d}</span>
          <span class="tile-text">
            <span class="tile-title">{esc(work["title"])}</span>
            <span class="tile-kicker">{esc(work["kicker"])}</span>
          </span>
          <span class="tile-go">走进场景<i>{ARROW}</i></span>
        </div>
      </a>'''


def render_more(data: dict) -> str:
    repo_url = f'https://github.com/{data["owner"]}/{data["repo"]}'
    return f'''      <a class="tile tile-more" href="{esc(repo_url)}" target="_blank" rel="noopener">
        <span class="more-plus">+</span>
        <span class="more-title">更多世界正在建造中</span>
        <span class="more-desc">这个合集不定时更新。新的动画场景做好后，会直接出现在这面墙上。</span>
        <span class="more-link">在 GitHub 关注更新{ARROW}</span>
      </a>'''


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
    tiles = "\n".join(render_tile(i, w) for i, w in enumerate(works))
    tiles += "\n" + render_more(data)

    pages_url = data["pagesUrl"].rstrip("/") + "/"
    cn_numbers = {1: "一", 2: "两", 3: "三", 4: "四", 5: "五", 6: "六", 7: "七", 8: "八", 9: "九", 10: "十"}
    count_cn = cn_numbers.get(len(works), str(len(works)))
    page = TEMPLATE.read_text(encoding="utf-8")
    for key, val in {
        "{{TILES}}": tiles,
        "{{COUNT}}": f"{len(works):02d}",
        "{{COUNT_CN}}": count_cn,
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
    print(f"已生成 {OUT.name} · {len(works)} 个实时缩略图 · {OUT.stat().st_size / 1024:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
