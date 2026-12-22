#!/usr/bin/env python3
"""Subset & embed-ready woff2 fonts for the gallery page.

Scans the visible text of scripts/gallery_template.html + projects.json, then
subsets two open-source variable fonts down to only the glyphs actually used:

  · Noto Sans SC         (weights 400 / 500 / 700)  —— Chinese & UI sans
  · Quicksand            (weights 500 / 600 / 700)  —— rounded Latin display

Output: fonts/*.woff2  (build_gallery.py inlines them as base64 into index.html)

Run again whenever new works introduce Chinese characters the subset lacks:
    python scripts/subset_fonts.py

Requires:  pip install fonttools brotli
Source TTFs are downloaded on first run into fonts/_src/ (git-ignored).
"""
from __future__ import annotations

import html
import json
import os
import re
import sys
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TEMPLATE = ROOT / "scripts" / "gallery_template.html"
MANIFEST = ROOT / "projects.json"
FONTS_DIR = ROOT / "fonts"
SRC_DIR = FONTS_DIR / "_src"

SOURCES = {
    "noto": (
        "NotoSansSC[wght].ttf",
        "https://raw.githubusercontent.com/google/fonts/main/ofl/notosanssc/NotoSansSC%5Bwght%5D.ttf",
    ),
    "quicksand": (
        "Quicksand[wght].ttf",
        "https://raw.githubusercontent.com/google/fonts/main/ofl/quicksand/Quicksand%5Bwght%5D.ttf",
    ),
}

TARGETS = [
    # (source key, weight, output file)
    ("noto", 400, "noto-sans-sc-400.woff2"),
    ("noto", 500, "noto-sans-sc-500.woff2"),
    ("noto", 700, "noto-sans-sc-700.woff2"),
    ("quicksand", 500, "quicksand-500.woff2"),
    ("quicksand", 600, "quicksand-600.woff2"),
    ("quicksand", 700, "quicksand-700.woff2"),
]

# Latin display font only needs printable ASCII + a few marks
LATIN_EXTRA = "éÉèàçñüöä’‘“”–—·…•×✦№©"


def visible_text() -> str:
    tpl = TEMPLATE.read_text(encoding="utf-8")
    tpl = re.sub(r"<style>.*?</style>", " ", tpl, flags=re.S | re.I)
    tpl = re.sub(r"<script>.*?</script>", " ", tpl, flags=re.S | re.I)
    body = html.unescape(re.sub(r"<[^>]+>", " ", tpl))
    # template placeholders / comments / css not needed
    data = json.loads(MANIFEST.read_text(encoding="utf-8"))
    parts = [body, Path(__file__).read_text(encoding="utf-8")]
    for w in data["works"]:
        for k in ("kicker", "title", "titleEn", "desc", "tags", "date"):
            v = w.get(k)
            if isinstance(v, list):
                parts.extend(v)
            elif v:
                parts.append(str(v))
    return "\n".join(parts)


def ensure_source(key: str) -> Path:
    name, url = SOURCES[key]
    dest = SRC_DIR / name
    if dest.is_file() and dest.stat().st_size > 100_000:
        return dest
    SRC_DIR.mkdir(parents=True, exist_ok=True)
    print(f"下载字体源文件 {name} …")
    proxy = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
    opener = urllib.request.build_opener(
        urllib.request.ProxyHandler({"https": proxy, "http": proxy} if proxy else {})
    )
    try:
        with opener.open(url, timeout=180) as resp:
            dest.write_bytes(resp.read())
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(
            f"下载失败：{exc}\n可手动下载后放到 {dest}\n  源地址：{url}"
        ) from exc
    return dest


def subset_font(src: Path, out: Path, text: str, wght: int) -> None:
    from fontTools.ttLib import TTFont
    from fontTools.subset import Options, Subsetter
    from fontTools.varLib import instancer

    font = TTFont(str(src))
    opts = Options()
    opts.layout_features = ["*"]
    opts.name_IDs = ["*"]
    opts.name_languages = ["*"]
    opts.notdef_outline = True
    opts.recalc_bounds = True
    opts.drop_tables += ["DSIG"]
    subsetter = Subsetter(options=opts)
    subsetter.populate(text=text)
    subsetter.subset(font)
    try:
        font = instancer.instantiateVariableFont(font, {"wght": wght}, inplace=False)
    except Exception as exc:  # noqa: BLE001
        raise SystemExit(f"实例化字重失败 {src.name}@{wght}: {exc}") from exc
    font.flavor = "woff2"
    font.save(str(out))
    return len(text)


def main() -> int:
    try:
        import brotli  # noqa: F401
        import fontTools  # noqa: F401
    except ImportError:
        print("缺少依赖，请先执行: pip install fonttools brotli", file=sys.stderr)
        return 1

    text = visible_text()
    cjk_chars = "".join(sorted(set(text)))
    latin_chars = "".join(sorted(set("".join(chr(c) for c in range(32, 127)) + LATIN_EXTRA)))
    FONTS_DIR.mkdir(parents=True, exist_ok=True)

    sources = {k: ensure_source(k) for k in SOURCES}
    for key, weight, fname in TARGETS:
        chars = cjk_chars if key == "noto" else latin_chars
        out = FONTS_DIR / fname
        subset_font(sources[key], out, chars, weight)
        print(f"  {fname}: {out.stat().st_size / 1024:.1f} KB  ({len(set(chars))} glyphs, wght {weight})")

    total = sum((FONTS_DIR / f).stat().st_size for *_, f in TARGETS) / 1024
    print(f"完成：{len(TARGETS)} 个子集字体，共 {total:.1f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
