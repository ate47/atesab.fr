# atesab.fr

Source of [atesab.fr](https://atesab.fr): my resume, in French and English, as a static site generated with
Python and Jinja2 from JSON files, and deployed to my web host by GitHub Actions.

> **AI notice:** this site, its code and its tooling were generated with AI (Claude). It only exists to
> present my work, it is not a showcase of my frontend skills.

```sh
uv sync
uv run atesab-serve   # live preview on http://127.0.0.1:8080
uv run atesab-site    # build into dist/
```

Content lives in `content/` (data) and `translations/` (texts per language). See [AGENTS.md](AGENTS.md) for the
project layout, how to edit content and papers, and how the deployment is configured.
