#!/usr/bin/env python3
"""Build the collection gallery (index.html) from projects.json + gallery_template.html.

Usage:
    python scripts/build_gallery.py

Adding a new work:
    1. put the single-file scene at  works/<id>/index.html
    2. put a 16:10 cover at            works/<id>/cover.webp  (1200x750 recommended)
    3. add one entry to projects.json
    4. (optional) if the new text contains Chinese characters not yet in the
       embedded font subset, re-run  python scripts/subset_fonts.py
    5. run this script and commit both the new folder and the rebuilt index.html

Fonts are subsetted from Noto Sans SC (CJK) and Quicksand (rounded Latin display)
and embedded as base64 woff2, so the page has zero external requests.
"""
from __future__ import annotations

import base64
import html
import json
import re
import sys
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
MANIFEST = ROOT / "projects.json"
TEMPLATE = ROOT / "scripts" / "gallery_template.html"
FONTS_DIR = ROOT / "fonts"
OUT = ROOT / "index.html"

FONT_FILES = [
    # (family, style, weight, file)
    ("Noto Sans SC", "normal", 400, "noto-sans-sc-400.woff2"),
    ("Noto Sans SC", "normal", 500, "noto-sans-sc-500.woff2"),
    ("Noto Sans SC", "normal", 700, "noto-sans-sc-700.woff2"),
    ("Quicksand", "normal", 500, "quicksand-500.woff2"),
    ("Quicksand", "normal", 600, "quicksand-600.woff2"),
    ("Quicksand", "normal", 700, "quicksand-700.woff2"),
]

ARROW = (
    '<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" '
    'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true">'
    '<path d="M2.8 8h10.4M9.2 3.8 13.4 8l-4.2 4.2"/></svg>'
)

CN_DIGITS = "零一二三四五六七八九"


def esc(value: str) -> str:
    return html.escape(str(value), quote=True)


def cn_count(n: int) -> str:
    if n < 10:
        return CN_DIGITS[n]
    if n == 10:
        return "十"
    if n < 20:
        return "十" + CN_DIGITS[n - 10]
    tens, ones = divmod(n, 10)
    return CN_DIGITS[tens] + "十" + (CN_DIGITS[ones] if ones else "")


def font_css() -> str:
    missing = [f for *_, f in FONT_FILES if not (FONTS_DIR / f).is_file()]
    if missing:
        raise SystemExit(
            "缺少内嵌字体: " + ", ".join(missing) + "\n请先运行: python scripts/subset_fonts.py"
        )
    rules = []
    for family, style, weight, fname in FONT_FILES:
        b64 = base64.b64encode((FONTS_DIR / fname).read_bytes()).decode("ascii")
        rules.append(
            f'@font-face{{font-family:"{family}";font-style:{style};font-weight:{weight};'
            f'font-display:swap;src:url(data:font/woff2;base64,{b64}) format("woff2")}}'
        )
    return "\n".join(rules)


def render_card(idx: int, total: int, work: dict) -> str:
    wid = work["id"]
    entry = f"works/{wid}/"
    cover = f"works/{wid}/cover.webp"
    display_date = work["date"].replace("-", ".")
    title_class = "card-title is-latin" if work.get("latinTitle") else "card-title"
    sub = f'<p class="card-sub">{esc(work["titleEn"])}</p>' if work.get("titleEn") else ""
    tags = "".join(f"<li>{esc(t)}</li>" for t in work.get("tags", []))
    # an odd count leaves the last card alone in its row: let it span the full width
    wide = " card--wide" if total % 2 == 1 and idx == total - 1 else ""
    return f'''      <article class="card{wide} reveal" style="--accent:{esc(work["accent"])};--i:{idx}">
        <a class="card-link" href="{esc(entry)}" aria-label="走进场景：{esc(work["title"])}">
          <figure class="card-media">
            <img src="{esc(cover)}" alt="{esc(work["kicker"])}《{esc(work["title"])}》场景预览" width="1200" height="750" decoding="async">
          </figure>
          <div class="card-body">
            <div class="card-meta">
              <span class="card-no">{idx + 1:02d}</span>
              <span class="card-kicker">{esc(work["kicker"])}</span>
              <span class="card-rule" aria-hidden="true"></span>
              <time class="card-date" datetime="{esc(work["date"])}">{esc(display_date)}</time>
            </div>
            <h3 class="{title_class}">{esc(work["title"])}</h3>
            {sub}
            <p class="card-desc">{esc(work["desc"])}</p>
            <div class="card-foot">
              <ul class="tags">{tags}</ul>
              <span class="card-go">走进场景{ARROW}</span>
            </div>
          </div>
        </a>
      </article>'''


def build_stage(works: list[dict]) -> str:
    """Hero showcase: three rounded stills fanned out, the newest one in front."""
    front = works[-1]
    left = works[-2] if len(works) > 1 else works[0]
    right = works[-3] if len(works) > 2 else works[0]

    def img(w: dict, alt: str) -> str:
        return (
            f'<img src="works/{esc(w["id"])}/cover.webp" alt="{esc(alt)}" '
            'width="1200" height="750" decoding="async">'
        )

    return (
        '        <div class="stage">\n'
        f'          <figure class="print print-a">{img(left, left["title"] + " 场景掠影")}</figure>\n'
        f'          <figure class="print print-b">{img(right, right["title"] + " 场景掠影")}</figure>\n'
        f'          <a class="print print-c" href="works/{esc(front["id"])}/" '
        f'aria-label="走进最新场景：{esc(front["title"])}">{img(front, front["title"] + " 场景预览")}</a>\n'
        '        </div>\n'
        f'        <p class="stage-cap"><em>Latest</em>{len(works):02d} · {esc(front["title"])} · '
        f'{esc(front["date"].replace("-", "."))}</p>'
    )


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
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", w.get("date", "")):
            errors.append(f"[{wid}] date 需为 YYYY-MM-DD")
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
    cards = "\n".join(render_card(i, len(works), w) for i, w in enumerate(works))

    latest = works[-1]
    latest_idx = len(works)
    first_ym = works[0]["date"][:7].replace("-", ".")
    last_ym = latest["date"][:7].replace("-", ".")
    timeline = f"{first_ym} — {last_ym}" if first_ym != last_ym else first_ym
    pages_url = data["pagesUrl"].rstrip("/") + "/"

    page = TEMPLATE.read_text(encoding="utf-8")
    replacements = {
        "{{CARDS}}": cards,
        "{{STAGE}}": build_stage(works),
        "{{FONTS}}": font_css(),
        "{{COUNT}}": f"{len(works):02d}",
        "{{COUNT_CN}}": cn_count(len(works)),
        "{{TIMELINE}}": timeline,
        "{{YEAR}}": str(date.today().year),
        "{{PAGES_URL}}": esc(pages_url),
        "{{REPO_URL}}": esc(f'https://github.com/{data["owner"]}/{data["repo"]}'),
        "{{LATEST_LINK}}": esc(f"works/{latest['id']}/"),
        "{{LATEST_TITLE}}": esc(latest["title"]),
        "{{LATEST_NO}}": f"{latest_idx:02d}",
    }
    for key, val in replacements.items():
        page = page.replace(key, val)
    leftover = re.findall(r"\{\{[A-Z_]+\}\}", page)
    if leftover:
        print(f"模板还有未替换的占位符: {sorted(set(leftover))}", file=sys.stderr)
        return 1

    OUT.write_text(page, encoding="utf-8", newline="\n")
    size_kb = OUT.stat().st_size / 1024
    print(f"已生成 {OUT.name} · {len(works)} 个场景 · {size_kb:.1f} KB（含内嵌字体）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
