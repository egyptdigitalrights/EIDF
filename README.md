# EIDF

**Website: https://egyptdigitalrights.github.io/** ([العربية](https://egyptdigitalrights.github.io/ar/))

The Egyptian Initiative for Digital Freedom (EIDF) is an independent research and documentation project. The information on this site is provided for general information and research purposes only.

## Repository layout

- `content/pages/` holds the English and Arabic About, Contact, and Legal pages.
- `content/research/<Folder>/` holds one study: `name-en.md` and `name-ar.md` (or `en.md` / `ar.md`) plus its images. Frontmatter is optional: the title comes from the first `#` heading, the description from the abstract, and the date from a line such as "21 December 2026". The first image in the folder is the cover.
- `theme/templates/` contains the base, home, article, and research-card templates.
- `theme/static/` contains the self-hosted CSS, one small script (search, theme, art rotation), Inter and Cairo fonts, logo, and ANSI artwork (`theme/static/Assets*/*.ans`, rendered to WebP at build time). Visitors make no third-party font or script requests.
- `eidf/` contains Markdown loading/validation, rendering, SEO/feed generation, ANSI formatting, and IndexNow submission.
- `build.py` generates the static site in `dist/`; `build.py ping` submits changed URLs to IndexNow.
- The generated site includes `robots.txt`, `sitemap.xml`, and combined plus English and Arabic RSS feeds (`rss.xml`, `en/rss.xml`, and `ar/rss.xml`).
- `.github/workflows/pages.yml` builds and deploys the site to GitHub Pages.

## Build locally

Requires Python 3.12. Create a virtual environment, install the pinned dependencies, and run the generator:

```sh
python -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements.txt
python build.py
python validate.py
```

The generated site is in `dist/`. Set `SITE_URL` when building for a different public URL; GitHub Pages sets it automatically in the deployment workflow.

Use fenced `ansi` blocks in research Markdown for colored ASCII artwork. They support standard and bright ANSI colors, 256-color codes, and 24-bit RGB codes; escape sequences may be pasted directly or written as `\x1b[...m`.

## Rights and reuse

Check permissions before reusing repository content or source code outside this project. Cairo and Inter are licensed under the SIL Open Font License; dependency licenses are governed by their respective packages.
