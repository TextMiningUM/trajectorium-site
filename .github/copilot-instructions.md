# Copilot Instructions — Trajectorium Site

## Project overview
Quarto-based bilingual website (English + Dutch) deployed to GitHub Pages at `trajectorium.ai`.
- `en/` — English Quarto project → outputs to `_site/en/`
- `nl/` — Dutch Quarto project → outputs to `_site/nl/`
- `images/` — shared assets used by both language sites
- `custom.scss` — shared theme (root level), referenced as `../custom.scss` in both `_quarto.yml`
- `.github/workflows/publish.yml` — builds both sites, runs `scripts/postprocess_site.py` and assembles `_publish/`
- `scripts/` — SEO tooling: `check_seo.py`, `optimize_images.py`, `postprocess_site.py`
- `docs/SEO.md` — SEO documentation (findings, setup, rules, manual actions)

## Rule: always mirror EN and NL
Every change — content, styling, layout, navigation — must be applied to **both `en/` and `nl/` simultaneously** in a single `multi_replace_string_in_file` call. Never commit a change to one language only.

## Rule: shared images
- All images — including those used in blog posts, notebooks, and slides — must be stored in the root `images/` folder.
- Never place images inside `en/` or `nl/` subfolders.
- Reference them in `.qmd` files as `../images/filename.png`.
- Quarto resolves this to an absolute `/images/` path at runtime.
- The deploy workflow already contains `cp -r images _publish/images` — **do not remove this line**.
- When adding new image subfolders, add a matching `cp -r` line in the workflow.

## Rule: new sections / subfolders
When creating a new content section (e.g. a new topic folder inside `en/` or `nl/`):
1. Create the folder + `index.qmd` in **both** `en/<section>/` and `nl/<section>/`.
2. Add the nav entry to **both** `en/_quarto.yml` and `nl/_quarto.yml`.
3. Verify the workflow copies any new static assets.

## Rule: deploy workflow integrity
The assemble step in `.github/workflows/publish.yml` must always produce:
```
_publish/
  index.html          ← root redirect
  404.html            ← bilingual not-found page (noindex)
  robots.txt          ← allow all crawlers + sitemap references
  en/                 ← compiled EN site (includes sitemap.xml)
  nl/                 ← compiled NL site (includes sitemap.xml)
  images/             ← shared images (cp -r images _publish/images)
```
If new shared asset folders are added to the repo root, add them here too.
The step `python3 scripts/postprocess_site.py` must run after both `quarto render` steps and before the assemble step (it adds hreflang and JSON-LD to `_site/`). Do not remove it.

## Rule: blog post SEO frontmatter
Every new blog post (EN and NL) must include the following in the YAML frontmatter, in this order:

```yaml
---
title: "..."                # max 60 characters (excluding * markers), main keyword first
description: "..."          # 120-160 characters, used as meta/OG description and search snippet
date: YYYY-MM-DD
author: "Jan Scholtes"
image: "https://trajectorium.ai/images/<filename>"   # optional but recommended; use absolute URL; identical in EN and NL
categories: [category1, category2]
lang: en                    # or nl
---
```

After the YAML frontmatter, include the image (if present) and immediately after it the reading time estimate. **Every image needs descriptive alt text** in the language of the page:

```markdown
![](https://trajectorium.ai/images/<filename>){fig-alt="Description of what the image shows" fig-align="center" .blog-hero-image}

*Estimated reading time: X minutes*   <!-- EN -->
*Geschatte leestijd: X minuten*       <!-- NL -->
```

Calculate reading time at 200 words per minute, rounded up to the nearest minute.

- **`author`**: always `"Jan Scholtes"` — required for E-E-A-T signal and author-page aggregation.
- **`image`**: absolute URL only (`https://trajectorium.ai/images/...`). Never relative paths — Quarto builds EN and NL as separate projects and relative paths break the listing and Open Graph previews. Omit the field if no matching image exists. EN and NL versions of a post must use the same `date` and `image`, because `scripts/postprocess_site.py` pairs them on that combination to generate hreflang links.
- **`description`**: written to work as both meta description and Open Graph description, 120-160 characters, self-contained.
- **`title`**: at most 60 characters (the site title ` – Trajectorium` is appended automatically). Put the main keyword first.
- **`categories`**: use existing categories where possible (`fundamentals`, `governance`, `text-to-action`, `sovereignty-edge`, `enterprise-strategy`, `education`, `efficiency`) to keep the taxonomy consistent.

## Rule: Key papers section
Every blog post must include a `**Key papers**` / `**Kernpublicaties**` section immediately after the closing italic source line and before the horizontal rule that introduces "Further reading". Format:

```markdown
*Based on "..." (Prof. dr. ir. J.C. Scholtes, ...).*

**Key papers**

- Author et al. (Year), *Paper Title* — [arXiv:XXXX.XXXXX](https://arxiv.org/abs/XXXX.XXXXX)
- Author et al. (Year), *Paper Title* — [DOI or journal link](https://...)

---

**Further reading on this site**
...
```

- 3-5 papers per post, most seminal or directly cited first.
- Always link to arXiv, DOI, or the original publisher — never to blog posts or news articles.
- Papers in italics, links inline with the paper reference.
- NL posts use `**Kernpublicaties**` with identical formatting.
- **This section is mandatory for every new blog post, including short posts.** Use arXiv where possible; always verify paper titles before publishing.

## Rule: SEO checklist for all new content
Full background is in `docs/SEO.md`. For every new or changed page or blog post (EN and NL):
1. **Metadata**: `title` max 60 characters, `description` 120-160 characters, absolute `image` URL (see frontmatter rule above).
2. **Alt text**: every image has descriptive alt text in the page language, written as `fig-alt="..."` for blog images (this avoids a visible caption). Never leave an image without alt text.
3. **Images**: store in root `images/`, then run `python scripts/optimize_images.py` (max 1600 px, converts large PNGs to JPG, rewrites references). Keep each image under 400 KB. Do not add `.heic` files.
4. **Headings**: one H1 (the title), then H2/H3 in order without skipping levels.
5. **Internal links**: at least 2 inline links to related posts, plus the "Further reading" section (3-6 links) and back-links from 2-4 related posts.
6. **Never add** a manual `<link rel="canonical">`, hreflang, Open Graph tags or JSON-LD in `_quarto.yml` or in a page. Quarto generates canonical and Open Graph tags, and `scripts/postprocess_site.py` adds hreflang and JSON-LD (BlogPosting, Person, Organization, BreadcrumbList).
7. **Homepage**: if the post is a pillar post, add it to the "Start here" / "Begin hier" section of both `index.qmd` files.
8. **Validate before every commit**: run `python scripts/check_seo.py`. Fix all errors; fix warnings or justify them.
9. **After publishing**: check the rendered page (title, canonical, hreflang, og tags) when the build changed, and refresh the LinkedIn Post Inspector for the new URL.
10. When the SEO setup itself changes (new script, new rule, new schema type), update `docs/SEO.md` in the same commit.

## Rule: styling
- Theme files: `custom.scss` (light, plus all rules) and `custom-dark.scss` (dark colour overrides) at repo root.
- Both `_quarto.yml` files reference them under `format.html.theme` (`light` and `dark`).
- Always update `custom.scss` for visual changes; never add inline `<style>` blocks. Use the semantic colour variables (`$surface`, `$line`, `$heading-color`, `$text-muted`, ...), not hard-coded colours, so dark mode keeps working.
- Quarto's Bootstrap build has no `.row` / `.col-md-*`: use `.card-grid cols-2|cols-3`, `.split-layout` and `.stat-row`. Never use `<aside>` in content.
- `scripts/postprocess_site.py` also restructures blog posts (hero under the title, reading time in the title meta, "Read next" block) and fills the homepage `<div id="latest-posts">`. Keep the reading-time line and that placeholder in the sources.
- Check layout changes in a local build (`quarto render` in `en/` and `nl/`, then `python scripts/postprocess_site.py`) in both light and dark mode.

## Rule: no emoji
Never use emoji or emoticons in any `.qmd` content file, page titles, navigation labels, card headings, or button text. Plain text and Unicode symbols (→) are allowed.

## Rule: no em-dashes
Never use em-dashes (`—`, U+2014) or their HTML entity (`&mdash;`) anywhere in site content. This includes `.qmd` files, `.md` files, `.yml` config, and `index.html`. Em-dashes are a strong signal of AI-generated text and undermine the site's credibility.

**Instead, use:**
- **Comma** for parenthetical inserts: "The model, trained on our data, works well."
- **Colon** for introducing lists or explanations: "The reason is simple: cost."
- **Period** for hard stops: "The model works. What matters is training data."
- **Parentheses** for asides: "The result (unsurprising) was a failure."

**En-dashes (`–`, U+2013) are allowed** for number ranges (2020–2024, pages 50–100).

## Rule: consistent styling
All new pages must follow the same layout patterns as the homepage: use CSS classes from `custom.scss` (`.feature-card`, `.hero-banner`, `.diagram-section`, etc.). Never add page-specific inline `<style>` blocks or override styles outside `custom.scss`.

## Rule: blog listing thumbnails
The blog overview (`en/blog/index.qmd`, `nl/blog/index.qmd`) is a 2-column grid with a fixed thumbnail height (`image-height`), styled in `custom.scss` (`.quarto-listing .card`). Keep both languages identical. Thumbnails are cropped from the top (`object-fit: cover`). If a new post image is a diagram or text-heavy graphic that must not be cropped, add its filename to the `object-fit: contain` selector list in `custom.scss`. Check the overview after adding a post.

## Rule: blog cross-linking
Every new blog post must be cross-linked with existing posts at publication time. Never publish a post in isolation.

**When publishing a new post:**
1. Add inline links within the new post's text wherever it references a concept already covered in another post (e.g. "as covered earlier on this site" becomes an actual link).
2. Add a **"Further reading on this site" / "Verder lezen op deze site"** section at the end of the new post with 3–6 bullet links to the most relevant existing posts, each with a one-line description.
3. Add a link back to the new post in the "Further reading" section of the 2–4 most thematically related existing posts (EN + NL simultaneously).

**Structural consistency:** Every blog post must end with:
- A horizontal rule (`---`)
- A `**Further reading on this site**` / `**Verder lezen op deze site**` heading
- 3–6 bullet links with one-line descriptions

**NL cross-link filenames:** Always use the NL filename in NL posts (e.g. `de-institutionele-slotgracht.qmd`, not `the-institutional-moat.qmd`).

## Rule: NL translation of technical terms
When writing Dutch (NL) translations of blog posts or other content, keep established AI and NLP technical terms in English and render them in *italics*. Do not force Dutch translations for terms that would read as unnatural or pedantic. Examples of terms to keep in English (italicised):

*fine-tuned*, *fine-tuning*, *graph* (in computational context), *transformer*, *token*, *tokenization*, *embedding*, *attention*, *self-attention*, *pipeline*, *chunk*, *chunking*, *reranker*, *reranking*, *RAG*, *guardrails*, *hallucination*, *gradient*, *bottleneck*, *benchmark*, *corpus*, *SFT*, *DPO*, *RLHF*, *preference learning*, *instruction-following*, *training signal*, *reinforcement learning*, *OCR*, *critic agent*, *deduplicated*

Dutch translations are fine for general concepts: *taalmodel* (language model), *geheugen* (memory), *redenering* (reasoning), *laag/lagen* (layer/layers), *beoordeling* (assessment), *bestuur* (governance).

## Rule: project documentation language
All project documentation (README, copilot-instructions, workflow comments, `.qmd` front matter comments) must be written in English.

## Rule: page layout
- Homepage (`index.qmd`): `page-layout: full`, `toc: false`
- Content pages (blog, notebooks, slides): default layout with TOC

## Rule: git workflow
- Branch: `main` — push directly, no PRs needed for content changes.
- Commit messages: concise, imperative, e.g. `Add: NL blog post on RAG`.
- **After every change: always `git add`, `git commit`, `git push` immediately.** Never leave changes uncommitted.
- After pushing, the GitHub Action rebuilds the site automatically. No manual rebuild is needed.

## Domain & config
- Live URL: `https://trajectorium.ai`
- EN site URL: `https://trajectorium.ai/en`
- NL site URL: `https://trajectorium.ai/nl`
- CNAME: `trajectorium.ai`
