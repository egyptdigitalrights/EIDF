# EIDF

The Egyptian Initiative for Digital Freedom (EIDF) is an independent research and documentation project. The information on this site is provided for general information and research purposes only.

## Repository layout

- `assets/fonts/` contains the Arabic regular and bold fonts and their license.
- `assets/images/logo.png` is the site logo.
- `content/` contains English and Arabic Markdown pages. Put article images in `content/images/`.
- `build.py` generates the static site in `dist/`.
- `.github/workflows/pages.yml` builds and deploys the site to GitHub Pages.

## Build locally

Requires Python 3.12. Install the pinned dependencies and run the generator:

```sh
python -m pip install -r requirements.txt
python build.py
```

The generated site is in `dist/`. Set `SITE_URL` when building for a different public URL; GitHub Pages sets it automatically in the deployment workflow.
