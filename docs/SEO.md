# SEO Documentation

How search engine optimization is set up for trajectorium.ai, why, and what to do for every new page. Last reviewed: 2026-12-15.

## 1. Findings from the audit

| # | Finding | Impact | Status |
|---|---------|--------|--------|
| 1 | Every page had a hard-coded `canonical` pointing to the homepage (`include-in-header` in `_quarto.yml`) | Search engines could ignore all blog posts | Fixed |
| 2 | No Open Graph or Twitter Card tags | No preview when shared on LinkedIn, X, Slack | Fixed |
| 3 | Hard-coded hreflang pointing to the homepage only | EN and NL posts not linked as translations | Fixed (per page, generated) |
| 4 | All images had empty alt text | Lost image search traffic, poor accessibility | Fixed |
| 5 | Hero images up to 3.5 MB (PNG) | Slow loading, poor Core Web Vitals | Fixed (now 20-350 KB) |
| 6 | Only a site-wide `Organization` JSON-LD block | No article, author or breadcrumb signals | Fixed |
| 7 | Titles up to 117 characters, descriptions up to 296 characters | Truncated in search results | Fixed |
| 8 | Long site title appended to every page title | `<title>` truncated in search results | Fixed (site title is now `Trajectorium`) |
| 9 | No `404.html` | Dead links gave the GitHub default page | Fixed |
| 10 | Homepage had no description, a blank `og:title` and a relative `og:image` | Weak homepage snippet and preview | Fixed |
| 11 | No internal links from the homepage to the best posts | Weak internal link structure | Fixed ("Start here" section) |
| 12 | Not yet connected to Search Console or Bing Webmaster Tools | No visibility into queries and indexing | Open (manual, section 5) |

## 2. How it works

### Quarto configuration (`en/_quarto.yml` and `nl/_quarto.yml`)

- `website.site-url`, `website.open-graph: true`, `website.twitter-card: true`: Quarto generates `og:*` and `twitter:*` tags from each page's `title`, `description` and `image`.
- `format.html.canonical-url: true`: Quarto generates a correct canonical per page. **Never add a manual `<link rel="canonical">`.**
- `website.title: "Trajectorium"`: short, so `<title>` is `Post title – Trajectorium`.

### Post-processing (`scripts/postprocess_site.py`)

Runs in the GitHub Action after both `quarto render` steps. It adds to every rendered page:

- **hreflang**: `en`, `nl` and `x-default` links for each EN/NL pair. Blog posts are paired by the combination of `date` and `image` in the frontmatter (filenames differ per language). Other pages are paired by identical path. **An EN and NL post therefore must share the same `date` and `image`.**
- **JSON-LD** (schema.org):
  - Blog posts: `BlogPosting` (headline, description, date, author, image, keywords, language), `Person` (Jan Scholtes), `Organization`, `BreadcrumbList`.
  - Homepage: `WebSite`, `Organization`, `Person`.
  - About page: `ProfilePage` with `Person`, plus `BreadcrumbList`.
  - All other pages: `BreadcrumbList`.

The script is idempotent (it can be run twice) and uses only the Python standard library.

It also changes the page layout (not only SEO):

- **Blog posts**: the hero image is moved directly under the title block, the "Estimated reading time" line is moved into the title block meta (author, date, reading time on one line), and a "Read next" / "Lees verder" block with the two most related posts (shared categories, newest first) is added at the end.
- **Homepage**: the empty `<div id="latest-posts"></div>` placeholder in both `index.qmd` files is replaced by the three newest posts.
- **Language switch**: the EN/NL link in the navbar points to the translated page instead of the other homepage.

Keep the "Estimated reading time" line and the `<div id="latest-posts">` placeholder in the sources; the script depends on them.

### Layout and theme

- `custom.scss` uses semantic colour variables (`$surface`, `$line`, `$heading-color`, ...). `custom-dark.scss` overrides them for the dark theme (`theme.light` / `theme.dark` in both `_quarto.yml` files). Use these variables, never hard-coded colours, in new rules.
- Quarto's Bootstrap build has no `.row` / `.col-md-*` classes. Use `.card-grid cols-2|cols-3`, `.split-layout` and `.stat-row` from `custom.scss`.
- Do not use `<aside>` in content: Quarto moves it to the margin column.
- Blog images use `{fig-alt="..."}` in the attributes (an empty `![]()` with `fig-alt`), so the alt text is not rendered as a visible caption.
- The slides page uses `<details class="slide-block">` blocks and a small filter script; new courses follow the same pattern.

### Other pieces

- `404.html` (repo root) is copied to `_publish/` by the workflow. It has `noindex`.
- `robots.txt` allows all crawlers and lists both sitemaps. Quarto generates `sitemap.xml` per language.
- The blog listings have `feed: true` (RSS at `/en/blog/index.xml` and `/nl/blog/index.xml`).
- The homepage has a "Start here" / "Begin hier" section that links to nine pillar posts. Update it when a new pillar post is published.

## 3. Rules for every new page or post

These rules are also in `.github/copilot-instructions.md`.

### Frontmatter

| Field | Rule |
|-------|------|
| `title` | At most 60 characters (without `*` markers), main keyword first. Quarto adds ` – Trajectorium`. |
| `description` | 120-160 characters, self-contained, no em-dashes. Used for the meta description and the social preview. |
| `image` | Absolute `https://trajectorium.ai/images/...` URL, same in EN and NL. |
| `date`, `author`, `categories`, `lang` | As described in the copilot instructions. |

### Images

- Stored in the root `images/` folder only.
- **Alt text is mandatory** for every image. For blog images use `![](https://trajectorium.ai/images/file.jpg){fig-alt="Description of what is shown" fig-align="center" .blog-hero-image}` (a caption-free alt text). Describe the content, not "image of". Write the alt text in the language of the page (EN and NL).
- Run `python scripts/optimize_images.py` after adding images. It caps the longest side at 1600 px, converts large opaque PNGs to JPG (quality 88) and rewrites all references. Target: under 400 KB per image.
- Do not add `.heic` or other non-web formats to `images/`.

### Content

- One H1 (the `title`), then H2 and H3 in order. Do not skip levels.
- At least 2 inline links to related posts (use the NL filename in NL posts), plus the "Further reading" section with 3-6 links.
- Add a back-link from 2-4 related existing posts (EN and NL).
- Key papers / Kernpublicaties section with arXiv or DOI links.
- No em-dashes, no emoji.

### Checks before every push

```powershell
python scripts/check_seo.py
```

The script checks frontmatter, title and description length, alt text, image existence and size, internal links, EN/NL pairing, required sections, em-dashes and emoji. Errors must be fixed. Warnings should be fixed or consciously accepted.

Optional local build check:

```powershell
cd en; quarto render; cd ../nl; quarto render; cd ..
python scripts/postprocess_site.py
```

Then open a page in `_site/` and check `<title>`, `canonical`, `hreflang`, `og:*` and the JSON-LD block. `_site/` is not committed (see `.gitignore`).

## 4. Scripts

| Script | Purpose | When |
|--------|---------|------|
| `scripts/check_seo.py` | Validates sources against the rules above | Before every push |
| `scripts/optimize_images.py` | Resizes and converts images, updates references | After adding images |
| `scripts/postprocess_site.py` | hreflang and JSON-LD in the rendered HTML | Automatically in the GitHub Action |

## 5. Manual actions (cannot be automated)

1. **Google Search Console**: add `https://trajectorium.ai` as a domain property (DNS TXT record at the domain registrar) or as a URL-prefix property (HTML tag). Submit `https://trajectorium.ai/en/sitemap.xml` and `https://trajectorium.ai/nl/sitemap.xml`.
2. **Bing Webmaster Tools**: import the site from Search Console, then submit the same sitemaps.
3. **Monthly review (15 minutes)**: in Search Console check Performance (queries, pages, click-through rate), Pages (indexing problems) and Core Web Vitals. Write new posts for queries with impressions but few clicks.
4. **After a major change**: run Lighthouse (Chrome DevTools, tab "Lighthouse") on the homepage and one post, for mobile. Target 90 or higher for Performance, Accessibility, Best Practices and SEO.
5. **Social previews**: after publishing a post, paste its URL in the LinkedIn Post Inspector to refresh the cached preview.

## 6. Open points and ideas

- Some older posts have 7-8 links in "Further reading" (target: 3-6). `check_seo.py` reports them as warnings.
- `lastmod` in the sitemap equals the build date for every page. It becomes accurate only if Quarto gets per-file modification dates; low priority.
- Topic hubs: the blog listing already has category pages. A hand-written overview page per theme (sovereignty, agents, governance) could be added later if Search Console shows demand.
- Optional: an `llms.txt` file at the site root with a short summary of the site and links to the pillar posts.
