# atesab.fr

Static resume site (French / English), generated with Python + Jinja2 and deployed by GitHub Actions.

## Layout

| Path | Role |
| --- | --- |
| `content/*.json` | Language-neutral data, one file per section: `site`, `experience`, `projects`, `education`, `skills`, `research`. Entries have an `id`. |
| `translations/<code>.json` | Every user-visible string of one language. Texts for each `id` live here. |
| `templates/` | `base.html.j2` (layout, menu, language switcher) and one template per page. |
| `static/` | Copied as-is to the site root (CSS, `lang.js`, `.htaccess`). `static/papers/` holds the paper PDFs. |
| `src/atesab_site/` | The typed build script (`models.py` = schema, `build.py` = renderer). |

## Commands

```sh
uv sync                      # install
uv run atesab-site           # build into dist/
uv run atesab-serve           # live preview on http://localhost:8080 (rebuilds on change)
uv run ruff format . && uv run ruff check .
uv run ty check
```

## Adding a language

1. Copy `translations/en.json` to `translations/<code>.json` (e.g. `de.json`) and translate it.
2. Build. It fails if any `id` from `content/` has no text or if a text is orphaned.

The default language (`default_language` in `content/site.json`) is served at `/`, the others at `/<code>/`.
A language switcher is generated automatically, and `lang.js` redirects first-time visitors to their
browser language (optional, the site works without JS).

## Pages

`/` (home), `/experience/`, `/research/`, `/projects/`, `/education/`, `/skills/`, and the same under `/en/`.
A page is only generated (and shown in the menu) if its content file is not empty.

## Research papers

Titles, authors and venues are in `content/research.json` and are **not translated**:

```json
{
  "id": "my-paper", "title": "...", "authors": ["A. Willerval", "..."],
  "venue": "...", "year": "2025",
  "url": "https://...",                                        // optional: link of the title
  "links": [{ "label": "DOI", "url": "https://doi.org/..." }]  // optional extra links
}
```

Documents are found by file name in `static/papers/`, no config needed:

| File | Link shown |
| --- | --- |
| `<id>.pdf` | PDF (also the title link if `url` is not set) |
| `<id>.presentation.pdf` | Slides / Présentation |
| `<id>.poster.pdf` | Poster |

`static/papers/thesis.pdf` is the thesis, described by the `thesis` object of `research.json` (title, optional
`year`); the status text ("unfinished, not reviewed") is `research.thesis_note` in the translations. Remove the
`thesis` object to hide the section.

The build fails on a PDF in that folder that matches no paper `id` or variant (typo guard).

## Adding an entry (job, project, ...)

Add it to the matching `content/*.json` with a new `id`, then add the text under that `id` in **every** file of
`translations/`.

## Deployment

`.github/workflows/deploy.yml` runs lint + type check + build, then uploads `dist/` over SFTP on every
push to `main`. Create a `production` environment in the repository settings with these secrets:

| Secret | Value |
| --- | --- |
| `DEPLOY_HOST` | SFTP host name |
| `DEPLOY_USER` / `DEPLOY_PASSWORD` | SFTP credentials |
| `DEPLOY_REMOTE_DIR` | Web root on the server (e.g. `www`) |
| `DEPLOY_KNOWN_HOSTS` | Output of `ssh-keyscan -t ed25519 <host>` (pins the server key) |

Files removed from the repository are not deleted on the server (no `--delete`, to avoid touching
anything else in the web root).
