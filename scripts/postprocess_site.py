"""Post-process the rendered EN and NL sites for SEO.

Run after both `quarto render` steps, from the repository root:

    python3 scripts/postprocess_site.py

What it does, per rendered page:
1. Injects hreflang alternates (en, nl, x-default) for EN/NL page pairs.
2. Injects schema.org JSON-LD: BlogPosting + BreadcrumbList for blog posts,
   WebSite + Organization on the homepages, ProfilePage + Person on the about
   page, and BreadcrumbList on all other pages.
3. Blog posts: moves the hero image directly under the title block, moves the
   "Estimated reading time" line into the title block meta, and appends a
   "Read next" block with the two most related posts (shared categories).
4. Points the EN/NL language switch in the navbar at the translated page.
5. Homepage: fills the `<div id="latest-posts">` placeholder with the three newest posts.

EN and NL blog posts have different filenames, so they are paired by the
combination of `date` and `image` in the frontmatter. Other pages are paired
by identical relative path. The script is idempotent and uses only the
standard library.
"""
import html as html_lib
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "https://trajectorium.ai"
LANGS = ("en", "nl")
LOGO = f"{BASE}/images/ComponentsofAgent.jpg"
ORG_ID = f"{BASE}/#organization"
PERSON_ID = f"{BASE}/#jan-scholtes"
PERSON_SAME_AS = [
    "https://www.linkedin.com/in/jscholtes/",
    "https://textmining.nu",
    "https://www.maastrichtuniversity.nl/research/department-advanced-computing-sciences",
]
SITE_DESCRIPTION = {
    "en": "Research and education platform focused on agentic AI, energy-efficient sovereign architectures, and responsible AI.",
    "nl": "Onderzoeks- en onderwijsplatform gericht op agentic AI, energiezuinige soevereine architecturen en verantwoorde AI.",
}
LABELS = {
    "en": {"home": "Home", "blog": "Blog"},
    "nl": {"home": "Home", "blog": "Blog"},
}
MARKER = "<!-- seo-postprocess -->"


def parse_frontmatter(text):
    match = re.match(r"---\r?\n(.*?)\r?\n---", text, re.S)
    meta = {}
    if not match:
        return meta
    for line in match.group(1).splitlines():
        kv = re.match(r"^([A-Za-z_-]+):\s*(.*?)\s*$", line)
        if not kv:
            continue
        key, value = kv.groups()
        if value.startswith("[") and value.endswith("]"):
            meta[key] = [v.strip().strip("\"'") for v in value[1:-1].split(",") if v.strip()]
        else:
            meta[key] = value.strip("\"'")
    return meta


def output_path(lang, qmd):
    return qmd.relative_to(ROOT / lang).with_suffix(".html").as_posix()


def public_url(lang, rel):
    if rel == "index.html":
        return f"{BASE}/{lang}/"
    if rel.endswith("/index.html"):
        return f"{BASE}/{lang}/{rel[: -len('index.html')]}"
    return f"{BASE}/{lang}/{rel}"


def is_post(qmd):
    return qmd.parent.name == "blog" and qmd.name != "index.qmd"


def collect_pages():
    pages = {lang: {} for lang in LANGS}
    for lang in LANGS:
        for qmd in sorted((ROOT / lang).rglob("*.qmd")):
            if any(part.startswith((".", "_")) for part in qmd.relative_to(ROOT).parts):
                continue
            rel = output_path(lang, qmd)
            meta = parse_frontmatter(qmd.read_text(encoding="utf-8"))
            pages[lang][rel] = {"qmd": qmd, "meta": meta, "post": is_post(qmd)}
    return pages


def build_pairs(pages):
    pairs, unpaired = [], []
    nl_posts = {
        (p["meta"].get("date"), p["meta"].get("image")): rel
        for rel, p in pages["nl"].items()
        if p["post"]
    }
    for en_rel, page in pages["en"].items():
        if page["post"]:
            key = (page["meta"].get("date"), page["meta"].get("image"))
            nl_rel = nl_posts.pop(key, None)
        else:
            nl_rel = en_rel if en_rel in pages["nl"] and not pages["nl"][en_rel]["post"] else None
        if nl_rel:
            pairs.append((en_rel, nl_rel))
        else:
            unpaired.append(f"en:{en_rel}")
    unpaired += [f"nl:{rel}" for rel in nl_posts.values()]
    return pairs, unpaired


def hreflang_links(en_url, nl_url):
    return (
        f'<link rel="alternate" hreflang="en" href="{en_url}" />\n'
        f'<link rel="alternate" hreflang="nl" href="{nl_url}" />\n'
        f'<link rel="alternate" hreflang="x-default" href="{en_url}" />\n'
    )


def person(lang):
    return {
        "@type": "Person",
        "@id": PERSON_ID,
        "name": "Jan Scholtes",
        "url": public_url(lang, "about.html"),
        "jobTitle": "Endowed Chair of Text Mining",
        "affiliation": {"@type": "CollegeOrUniversity", "name": "Maastricht University"},
        "sameAs": PERSON_SAME_AS,
    }


def organization(lang):
    return {
        "@type": "Organization",
        "@id": ORG_ID,
        "name": "Trajectorium",
        "url": BASE,
        "logo": LOGO,
        "description": SITE_DESCRIPTION[lang],
        "founder": {"@id": PERSON_ID},
    }


def breadcrumb(lang, rel, title):
    labels = LABELS[lang]
    items = [(labels["home"], public_url(lang, "index.html"))]
    if rel.startswith("blog/") and rel != "blog/index.html":
        items.append((labels["blog"], public_url(lang, "blog/index.html")))
    if rel != "index.html":
        items.append((title, public_url(lang, rel)))
    return {
        "@type": "BreadcrumbList",
        "itemListElement": [
            {"@type": "ListItem", "position": i, "name": name, "item": url}
            for i, (name, url) in enumerate(items, 1)
        ],
    }


def structured_data(lang, rel, page, canonical):
    meta = page["meta"]
    title = meta.get("title") or meta.get("pagetitle") or "Trajectorium"
    graph = []
    if rel == "index.html":
        graph.append(
            {
                "@type": "WebSite",
                "@id": f"{BASE}/#website",
                "name": "Trajectorium",
                "url": f"{BASE}/{lang}/",
                "inLanguage": lang,
                "description": meta.get("description", SITE_DESCRIPTION[lang]),
                "publisher": {"@id": ORG_ID},
            }
        )
        graph.append(organization(lang))
        graph.append(person(lang))
    elif page["post"]:
        post = {
            "@type": "BlogPosting",
            "headline": title,
            "description": meta.get("description", ""),
            "datePublished": meta.get("date"),
            "dateModified": meta.get("date"),
            "inLanguage": lang,
            "mainEntityOfPage": {"@type": "WebPage", "@id": canonical},
            "author": {"@id": PERSON_ID},
            "publisher": {"@id": ORG_ID},
        }
        if meta.get("image"):
            post["image"] = meta["image"]
        if meta.get("categories"):
            post["keywords"] = ", ".join(meta["categories"])
        graph += [post, person(lang), organization(lang)]
    elif rel == "about.html":
        graph.append(
            {
                "@type": "ProfilePage",
                "name": title,
                "url": canonical,
                "inLanguage": lang,
                "mainEntity": person(lang),
            }
        )
    if rel != "index.html":
        graph.append(breadcrumb(lang, rel, title))
    return {"@context": "https://schema.org", "@graph": graph}


def jsonld_block(data):
    payload = json.dumps(data, ensure_ascii=False, indent=2).replace("</", "<\\/")
    return f'<script type="application/ld+json">\n{payload}\n</script>\n'


READING_RE = re.compile(r"<p><em>(?:Estimated reading time|Geschatte leestijd):\s*([^<]+?)</em></p>\s*")
HERO_RE = re.compile(
    r'<div class="quarto-figure[^"]*">(?:(?!</div>).)*?blog-hero-image(?:(?!</div>).)*?</div>\s*', re.S
)
HEADER_END = "</header>"
READ_NEXT_RE = re.compile(r'<section class="read-next".*?</section>\s*', re.S)
READ_NEXT_TITLE = {"en": "Read next", "nl": "Lees verder"}
READING_LABEL = {"en": "Reading time", "nl": "Leestijd"}


def restructure_post(html, lang):
    """Show the hero image first and move the reading time into the title block meta."""
    start = html.find('<header id="title-block-header"')
    if start < 0:
        return html
    end = html.find(HEADER_END, start)
    if end < 0:
        return html

    reading = READING_RE.search(html, end)
    header = html[start:end]
    if reading and "quarto-title-meta-reading" not in header and "quarto-title-meta" in header:
        value = reading.group(1)
        html = html[: reading.start()] + html[reading.end():]
        idx = header.rfind("</div>")
        item = (
            '<div class="quarto-title-meta-reading">\n'
            f'<div class="quarto-title-meta-heading">{READING_LABEL[lang]}</div>\n'
            f'<div class="quarto-title-meta-contents"><p>{value}</p></div>\n'
            "</div>\n"
        )
        html = html[: start + idx] + item + html[start + idx:]
        end = html.find(HEADER_END, start)

    end += len(HEADER_END)
    hero = HERO_RE.search(html, end)
    if hero:
        block = hero.group(0)
        html = html[: hero.start()] + html[hero.end():]
        html = html[:end] + "\n" + block + html[end:]
    return html


def related_posts(lang, rel, pages, limit=2):
    me = pages[lang][rel]["meta"]
    mine = set(me.get("categories", []))
    scored = []
    for other_rel, page in pages[lang].items():
        if not page["post"] or other_rel == rel:
            continue
        shared = len(mine & set(page["meta"].get("categories", [])))
        scored.append((shared, page["meta"].get("date", ""), other_rel))
    scored.sort(reverse=True)
    return [r for _, _, r in scored[:limit]]


def md_inline(text):
    return re.sub(r"\*([^*]+)\*", r"<em>\1</em>", html_lib.escape(text, quote=False))


def post_card(meta, href):
    cats = meta.get("categories", [])
    image = meta.get("image")
    img = f'<img loading="lazy" src="{html_lib.escape(image)}" alt="">' if image else ""
    return (
        f'<a class="post-card" href="{href}">{img}<div class="post-card-body">'
        f'<span class="post-card-cat">{html_lib.escape(cats[0]) if cats else ""}</span>'
        f"<h3>{md_inline(meta.get('title', ''))}</h3>"
        f"<p>{html_lib.escape(meta.get('description', ''))}</p></div></a>"
    )


def read_next_block(lang, rel, pages):
    cards = [
        post_card(pages[lang][other]["meta"], other.rsplit("/", 1)[-1])
        for other in related_posts(lang, rel, pages)
    ]
    if not cards:
        return ""
    return (
        '<section class="read-next">\n'
        f"<h2>{READ_NEXT_TITLE[lang]}</h2>\n"
        f'<div class="card-grid cols-2">\n{chr(10).join(cards)}\n</div>\n</section>\n'
    )


LATEST_RE = re.compile(r'<div id="latest-posts">\s*</div>')


def latest_posts_block(lang, pages, limit=3):
    posts = sorted(
        ((p["meta"].get("date", ""), rel) for rel, p in pages[lang].items() if p["post"]),
        reverse=True,
    )[:limit]
    cards = [post_card(pages[lang][rel]["meta"], rel) for _, rel in posts]
    return f'<div class="card-grid cols-3">\n{chr(10).join(cards)}\n</div>'


def inject(html_path, block, lang=None, rel=None, pages=None, switch=None):
    html = html_path.read_text(encoding="utf-8")
    html = re.sub(rf"{re.escape(MARKER)}.*?{re.escape(MARKER)}\n?", "", html, flags=re.S)
    html = re.sub(r'<link rel="alternate" hreflang="[^"]*"[^>]*>\s*', "", html)
    if "</head>" not in html:
        return False
    html = html.replace("</head>", f"{MARKER}\n{block}{MARKER}\n</head>", 1)

    if pages and pages[lang][rel]["post"]:
        html = restructure_post(html, lang)
        html = READ_NEXT_RE.sub("", html)
        extra = read_next_block(lang, rel, pages)
        if extra and "</main>" in html:
            html = html.replace("</main>", extra + "</main>", 1)
    elif pages and rel == "index.html":
        html = LATEST_RE.sub(lambda _: latest_posts_block(lang, pages), html)

    if switch:
        other = "nl" if lang == "en" else "en"
        html = html.replace(
            f'<a class="nav-link" href="{BASE}/{other}/">',
            f'<a class="nav-link" href="{switch}">',
        )
    html_path.write_text(html, encoding="utf-8")
    return True


def main():
    pages = collect_pages()
    pairs, unpaired = build_pairs(pages)
    if unpaired:
        print("WARNING: unpaired pages:", ", ".join(sorted(unpaired)))

    paired = {}
    for en_rel, nl_rel in pairs:
        paired[("en", en_rel)] = (en_rel, nl_rel)
        paired[("nl", nl_rel)] = (en_rel, nl_rel)

    count = 0
    for lang in LANGS:
        for rel, page in pages[lang].items():
            path = ROOT / "_site" / lang / rel
            if not path.exists():
                print(f"ERROR: missing rendered file {path}")
                sys.exit(1)
            canonical = public_url(lang, rel)
            block = ""
            switch = None
            if (lang, rel) in paired:
                en_rel, nl_rel = paired[(lang, rel)]
                block += hreflang_links(public_url("en", en_rel), public_url("nl", nl_rel))
                switch = public_url("nl", nl_rel) if lang == "en" else public_url("en", en_rel)
            block += jsonld_block(structured_data(lang, rel, page, canonical))
            if inject(path, block, lang, rel, pages, switch):
                count += 1
    print(f"post-processed {count} pages ({len(pairs)} EN/NL pairs)")


if __name__ == "__main__":
    main()
