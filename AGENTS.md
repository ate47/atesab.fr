# AGENTS.md

Guidance for AI agents (and humans) working on this repository: the static resume site of atesab.fr,
in French (default) and English, generated with Python + Jinja2 and deployed over SFTP by GitHub Actions.

## Rules

- **Never delete, overwrite or generate files in `static/papers/`.** These are the owner's real PDFs, and the
  owner may add new ones at any time, possibly before they are committed. For tests that need PDFs, use a
  temporary copy of the repo.
- Do not commit or push unless asked.
- Content is public: do not add personal data that is not already in `content/` (e.g. no phone number).
- Paper titles, authors and venues are English and are **never translated**.
- Python is typed. `ruff` (format + lint) and `ty` must pass, they also run in CI.

## Commands

```sh
uv sync                      # install
uv run atesab-site           # build into dist/ (gitignored)
uv run atesab-serve          # live preview on http://127.0.0.1:8080, rebuilds + reloads on change
uv run ruff format . && uv run ruff check .
uv run ty check
```

`atesab-serve` takes `--port` and `--host`. Port 8000 is often taken on the owner's machine.

## Layout

| Path | Role |
| --- | --- |
| `content/*.json` | Language-neutral data, one file per section: `site`, `experience`, `projects`, `education`, `skills`, `research`. Entries have an `id`. |
| `translations/<code>.json` | Every user-visible string of one language, including the text of each `id`. |
| `templates/` | `base.html.j2` (layout, menu, language switcher, footer) and one template per page. |
| `static/` | Copied as-is to the site root: `style.css`, `lang.js`, `.htaccess`, `papers/`, favicons. |
| `src/atesab_site/` | `models.py` (pydantic schema), `build.py` (renderer, validation), `serve.py` (dev server). |
| `.github/workflows/` | `build.yml` (lint, types, build, then SFTP upload of `dist/` on `main`). |

## Style

Light theme only (white page, dark green accent), flat full-width layout without cards (timeline rows for experience and education, year rows for papers, one row per project with its picture on the left), plain hand-written CSS in `static/style.css`, no JS
and no external font or CDN (the `.htaccess` CSP only allows same-origin resources). The print stylesheet hides
the menu and images.

**Project pictures:** drop `static/images/projects/<project id>.(webp|png|jpg|jpeg|svg)`; it is picked up by file
name. Projects without one use `static/images/project-default.svg`. Existing pictures are 640x360 WebP
(16:9): screenshots cropped to 16:9, icons and memes centred on a white canvas. The build fails on an image that matches no
project id or on two images for the same id.

**Icons and flags:** inline SVG in `templates/_icons.html.j2` (no external file, the CSP only allows same-origin
resources). `icon(name)` is used for the contact links (keyed by the link `id` of `content/site.json`), the menu
(keyed by page) and the skill groups (keyed by skill `id`). An unknown name gets a plain dot (an "external link"
icon for contact links); add it to the macro. `flag(code)` draws the flag of a language code (`fr`, `en`) in the
language switcher, and nothing for a language without one.

## Home page

`content/site.json` has an optional `location` (shown under the summary with a pin, linked to `location_url`, an OpenStreetMap page) and an optional `photo`
(a file of `static/`, `/images/profile.webp`, a copy of the GitHub avatar: it is a static copy on purpose, the
CSP forbids third-party images and hotlinking would leak visitors' IPs). The build fails if `photo` is missing.

## Favicon

`favicon.ico`, `icon-192.png` and `apple-touch-icon.png` in `static/` come from `as.jpg` (repo root, not deployed),
cropped to the square `(1110, 70, 2710, 1670)` around the head and resized with Pillow
(`uv run --with pillow python ...`, Pillow is not a project dependency).

## Pages and languages

Pages: `/` (home), `/experience/`, `/research/`, `/projects/`, `/education/`, `/skills/`, `/legal/`. The default language
(`default_language` in `content/site.json`) is served at the root, every other one under `/<code>/`.
A page is generated, and shown in the menu, only if its content is not empty, except `/legal/` (the legal notice),
which is always generated and linked from the footer. It also covers `tools.atesab.fr`, so keep its URL stable.
Its text is `legal` in each translation file. The language switcher stays on the
same page. `lang.js` optionally redirects first-time visitors to their browser language.

**Add a language:** copy `translations/en.json` to `translations/<code>.json` and translate it.
**Add an entry** (job, project, degree, skill group): add it to the matching `content/*.json` with a new `id`,
then add its text under that `id` in **every** translation file. The build fails on a missing or orphaned id.

**Projects** are grouped: `content/projects.json` is a list of groups (`id`, `projects`). A project has a
`name` (proper noun, not translated), an optional `url` (repository, links the name), optional `links`
(label + url, shown as buttons) and `tech` tags. Group titles are `project_groups.<id>` and descriptions are
`projects.<id>.description` in each translation file.

In translated texts, `**word**` renders as bold; nothing else is interpreted (except `{email}` in `legal`
paragraphs, replaced by a link to `site.email`). `ui.footer` must contain `{link}`
(replaced by the link to `site.repo_url`, labelled `ui.footer_link`).

## Research

`content/research.json` holds `profile_links` (ids of links of `site.json`: Google Scholar, ORCID), an optional `thesis`
object and the `papers`, grouped by `year` on the page (newest first):

```json
{ "id": "my-paper", "title": "...", "authors": ["A. Willerval", "..."], "venue": "...", "year": "2025",
  "links": [{ "label": "DOI", "url": "https://doi.org/..." }] }
```

Documents are found by file name in `static/papers/`, no config needed:

| File | Link shown |
| --- | --- |
| `<id>.pdf` | PDF |
| `<id>.presentation.pdf` | Slides / Présentation |
| `<id>.poster.pdf` | Poster |
| `thesis.pdf` | Link of the thesis section (needs the `thesis` object, status text is `research.thesis_note`) |

The build fails on a PDF in that folder that matches no paper `id` or variant (typo guard).

## Deployment

`build.yml` is the only workflow: on pull requests and pushes it runs ruff, ty and the build. The last step,
`uv run atesab-deploy` (`src/atesab_site/deploy.py`, paramiko), only runs on a push to `main` (or a manual run
on `main`) **and** when the three secrets below are set. It connects over SFTP (password; the server key is not pinned),
uploads `dist/` to `~/www.new`, deletes `~/www` recursively, then renames `www.new` to `www`. The job uses the `production` GitHub environment (its URL, https://atesab.fr/, is shown on the deployment). The remote
directory is `www`, hard-coded. Anything else in `~/www` is lost on every deploy.

| Secret | Value |
| --- | --- |
| `DEPLOY_HOST` | SFTP host name |
| `DEPLOY_USER` / `DEPLOY_PASSWORD` | SFTP credentials |
