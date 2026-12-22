# EIDF

The Egyptian Initiative for Digital Freedom (EIDF) is an independent research and documentation project. The information on this site is provided for general information and research purposes only.

## Repository layout

- `assets/fonts/` contains the bundled Inter variable font and its license. The Arabic font, Cairo, is downloaded from a pinned, checksum-verified npm package during the build and served from the site itself, so visitors make no third-party font requests.
- `assets/images/logo.png` is the site logo.
- `content/` contains English and Arabic Markdown pages. Longer article bodies can live in `content/research/` and be referenced from a page's frontmatter with `content_file: research/<slug>.<lang>.md`; the referenced text is rendered on the page and included in search. Give language versions the same page slug (for example, `study.en.md` and `study.ar.md`) so the site links them as translations.
- Put article images in `content/images/`; `content/ascii-art.ans` is the colored landing-page hero.
- `build.py` generates the static site in `dist/`.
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
