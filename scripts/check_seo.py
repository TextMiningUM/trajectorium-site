"""SEO and content-rule checks for the EN/NL Quarto sources.

Run from the repository root before every push:

    python scripts/check_seo.py

Exit code 1 when there are errors; warnings never fail the run.
Uses only the standard library.
"""
import re
import sys
from pathlib import Path
from urllib.parse import unquote

ROOT = Path(__file__).resolve().parent.parent
LANGS = ("en", "nl")
EM_DASH = "\u2014"
REQUIRED_FIELDS = ["title", "description", "date", "author", "categories", "lang"]
TITLE_MAX = 60
DESC_MIN, DESC_MAX = 120, 160
IMAGE_MAX_KB = 400
EMOJI = re.compile("[\U0001F300-\U0001FAFF\u2600-\u27BF]")

errors, warnings = [], []


def err(path, msg):
    errors.append(f"{path.relative_to(ROOT).as_posix()}: {msg}")


def warn(path, msg):
    warnings.append(f"{path.relative_to(ROOT).as_posix()}: {msg}")


def frontmatter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---\r?\n", text, re.S)
    meta = {}
    if not match:
        return meta, text
    for line in match.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_-]+):\s*(.*?)\s*$", line)
        if kv:
            meta[kv.group(1)] = kv.group(2).strip("\"'")
    return meta, text[match.end():]


def check_post(path, lang, meta, body, text):
    for field in REQUIRED_FIELDS:
        if field not in meta:
            err(path, f"missing frontmatter field '{field}'")
    if meta.get("author") and meta["author"] != "Jan Scholtes":
        err(path, "author must be 'Jan Scholtes'")
    if meta.get("lang") and meta["lang"] != lang:
        err(path, f"lang is '{meta['lang']}', expected '{lang}'")
    image = meta.get("image")
    if not image:
        warn(path, "no image in frontmatter (needed for social previews)")
    elif not image.startswith("https://trajectorium.ai/images/"):
        err(path, "image must be an absolute https://trajectorium.ai/images/ URL")
    title = meta.get("title", "").replace("*", "")
    if len(title) > TITLE_MAX:
        warn(path, f"title is {len(title)} chars (max {TITLE_MAX} recommended)")
    desc = meta.get("description", "")
    if desc and not DESC_MIN <= len(desc) <= DESC_MAX:
        warn(path, f"description is {len(desc)} chars (target {DESC_MIN}-{DESC_MAX})")
    reading = "Estimated reading time" if lang == "en" else "Geschatte leestijd"
    if reading not in body:
        err(path, f"missing '{reading}' line")
    papers = "**Key papers**" if lang == "en" else "**Kernpublicaties**"
    if papers not in body:
        err(path, f"missing {papers} section")
    further = (
        "**Further reading on this site**" if lang == "en" else "**Verder lezen op deze site**"
    )
    if further not in body:
        err(path, f"missing {further} section")
    else:
        links = re.findall(r"^- \[", body.split(further, 1)[1], re.M)
        if not 3 <= len(links) <= 6:
            warn(path, f"'Further reading' has {len(links)} links (target 3-6)")
    internal = re.findall(r"\]\((?!https?:|#|mailto:)([^)\s]+)\)", body)
    if len(internal) < 2:
        warn(path, "fewer than 2 internal links (cross-link with related posts)")


def check_common(path, text, body):
    if EM_DASH in text or "&mdash;" in text:
        err(path, "contains an em-dash")
    if EMOJI.search(text):
        err(path, "contains an emoji")
    for match in re.finditer(r"!\[([^\]]*)\]\(([^)\s]+)\)(\{[^}]*\})?", body):
        alt, target, attrs = match.groups()
        has_fig_alt = bool(attrs and re.search(r'fig-alt="[^"]+"', attrs))
        if not alt.strip() and not has_fig_alt:
            err(path, f"image without alt text: {target}")
        name = re.match(r"https://trajectorium\.ai/images/(.+)|\.\./images/(.+)", target)
        if name:
            file = ROOT / "images" / unquote(name.group(1) or name.group(2))
            if not file.exists():
                err(path, f"image file not found: {file.name}")
    for match in re.finditer(r"\]\(([^)#\s]+\.(?:qmd|html))(?:#[^)]*)?\)", body):
        target = match.group(1)
        if target.startswith("http"):
            continue
        base = (path.parent / target).resolve()
        if not base.exists() and not base.with_suffix(".qmd").exists():
            err(path, f"broken internal link: {target}")


def check_images():
    for file in sorted((ROOT / "images").iterdir()):
        if file.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}:
            kb = file.stat().st_size / 1024
            if kb > IMAGE_MAX_KB:
                warn(file, f"{kb:.0f} KB (run scripts/optimize_images.py)")
        elif file.name != ".gitkeep":
            warn(file, "unexpected file type in images/")


def check_pairs(posts):
    keys = {lang: {} for lang in LANGS}
    for lang, path, meta in posts:
        keys[lang][(meta.get("date"), meta.get("image"))] = path
    for lang, other in (("en", "nl"), ("nl", "en")):
        for key, path in keys[lang].items():
            if key not in keys[other]:
                err(path, f"no {other.upper()} counterpart with the same date and image")


def main():
    posts = []
    for lang in LANGS:
        for path in sorted((ROOT / lang).rglob("*.qmd")):
            if any(p.startswith((".", "_")) for p in path.relative_to(ROOT).parts):
                continue
            text = path.read_text(encoding="utf-8")
            meta, body = frontmatter(text)
            check_common(path, text, body)
            if "description" not in meta:
                err(path, "missing description")
            if path.parent.name == "blog" and path.name != "index.qmd":
                check_post(path, lang, meta, body, text)
                posts.append((lang, path, meta))
    check_pairs(posts)
    check_images()

    for line in warnings:
        print("WARN ", line)
    for line in errors:
        print("ERROR", line)
    print(f"\n{len(posts)} posts checked: {len(errors)} errors, {len(warnings)} warnings")
    sys.exit(1 if errors else 0)


if __name__ == "__main__":
    main()
