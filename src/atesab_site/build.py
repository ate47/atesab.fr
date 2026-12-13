"""Render the static site into ``dist/`` from ``content/`` and ``translations/``."""

from __future__ import annotations

import argparse
import json
import re
import shutil
import sys
from dataclasses import dataclass
from pathlib import Path

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markupsafe import Markup, escape
from pydantic import TypeAdapter, ValidationError

from .models import (
    Content,
    EducationData,
    ExperienceData,
    ProjectGroupData,
    ResearchData,
    SiteData,
    SkillGroupData,
    Translation,
)

# Order of the menu. "home" always exists, the others only when their content is not empty.
EN_DASH = chr(0x2013)
# static/papers/{id}.pdf is the paper; {id}.<variant>.pdf are extra documents. Shown in this order.
PAPER_VARIANTS = ("presentation", "poster")
PAGES = ("home", "experience", "research", "projects", "education", "skills")


class BuildError(Exception):
    """Raised when the content is inconsistent; the build must fail."""


@dataclass(frozen=True)
class LangLink:
    code: str
    name: str
    html_lang: str
    url: str  # url of the *current page* in this language


@dataclass(frozen=True)
class PaperFile:
    kind: str  # "pdf" or one of PAPER_VARIANTS; also the key of the label in the translations
    url: str


@dataclass(frozen=True)
class NavItem:
    key: str
    label: str
    url: str
    current: bool


def page_url(page: str, lang: str, default: str) -> str:
    prefix = "" if lang == default else f"/{lang}"
    path = "/" if page == "home" else f"/{page}/"
    return f"{prefix}{path}" if prefix else path


def available_pages(content: Content) -> list[str]:
    non_empty = {
        "experience": bool(content.experience),
        "research": bool(content.research.papers),
        "projects": bool(content.projects),
        "education": bool(content.education),
        "skills": bool(content.skills),
    }
    return [p for p in PAGES if p == "home" or non_empty[p]]


def format_date(value: str | None) -> str:
    """'2022-09' -> '09/2022'; '2020' -> '2020'."""
    if value is None:
        return ""
    year, _, month = value.partition("-")
    return f"{month}/{year}" if month else year


_BOLD = re.compile(r"\*\*(.+?)\*\*")


def markup(value: str) -> Markup:
    """Escape the text, then turn **bold** into <strong>. Nothing else is interpreted."""
    return Markup(_BOLD.sub(r"<strong>\1</strong>", str(escape(value))))  # noqa: S704


def date_range(start: str, end: str | None, ongoing: str) -> str:
    """'2022-09', None -> '09/2022 - <ongoing>'; same start and end collapses to one date."""
    if end == start:
        return format_date(start)
    return f"{format_date(start)} {EN_DASH} {format_date(end) if end else ongoing}"


def load_json[T](path: Path, adapter: TypeAdapter[T]) -> T:
    try:
        return adapter.validate_json(path.read_text(encoding="utf-8"))
    except OSError as exc:
        raise BuildError(f"{path}: {exc.strerror}") from exc
    except ValidationError as exc:
        raise BuildError(f"{path}:\n{exc}") from exc
    except json.JSONDecodeError as exc:
        raise BuildError(f"{path}: invalid JSON: {exc}") from exc


def load_content(directory: Path) -> Content:
    return Content(
        site=load_json(directory / "site.json", TypeAdapter(SiteData)),
        experience=load_json(directory / "experience.json", TypeAdapter(list[ExperienceData])),
        projects=load_json(directory / "projects.json", TypeAdapter(list[ProjectGroupData])),
        education=load_json(directory / "education.json", TypeAdapter(list[EducationData])),
        skills=load_json(directory / "skills.json", TypeAdapter(list[SkillGroupData])),
        research=load_json(directory / "research.json", TypeAdapter(ResearchData)),
    )


def check_consistency(content: Content, code: str, tr: Translation) -> list[str]:
    """Every id declared in content/ needs a text, and no text may be orphaned."""
    expected = {
        "links": {x.id for x in content.site.links},
        "experience": {x.id for x in content.experience},
        "project_groups": {g.id for g in content.projects},
        "projects": {x.id for g in content.projects for x in g.projects},
        "education": {x.id for x in content.education},
        "skills": {x.id for x in content.skills},
    }
    actual = {
        "links": set(tr.links),
        "experience": set(tr.experience),
        "project_groups": set(tr.project_groups),
        "projects": set(tr.projects),
        "education": set(tr.education),
        "skills": set(tr.skills),
    }
    errors: list[str] = []
    if "{link}" not in tr.ui.footer:
        errors.append(f"{code}: ui.footer must contain {{link}}")
    for section, ids in expected.items():
        errors += [f"{code}: missing '{section}.{i}'" for i in sorted(ids - actual[section])]
        errors += [f"{code}: unknown '{section}.{i}'" for i in sorted(actual[section] - ids)]
    return errors


def find_paper_files(content: Content, root: Path) -> tuple[dict[str, list[PaperFile]], list[str]]:
    """Look for static/papers/{id}.pdf and {id}.<variant>.pdf; report files matching nothing."""
    directory = root / "static" / "papers"
    ids = {p.id for p in content.research.papers}
    if content.research.thesis:
        ids.add("thesis")  # static/papers/thesis.pdf
    found: dict[str, dict[str, PaperFile]] = {i: {} for i in ids}
    errors: list[str] = []
    for path in sorted(directory.glob("*.pdf")):
        paper_id, _, rest = path.name.removesuffix(".pdf").partition(".")
        kind = rest or "pdf"
        if paper_id not in ids or kind not in ("pdf", *PAPER_VARIANTS):
            errors.append(
                f"static/papers/{path.name}: expected <paper id>.pdf or "
                f"<paper id>.({'|'.join(PAPER_VARIANTS)}).pdf, ids: {', '.join(sorted(ids))}"
            )
        else:
            found[paper_id][kind] = PaperFile(kind, f"/papers/{path.name}")
    ordered = {i: [f[k] for k in ("pdf", *PAPER_VARIANTS) if k in f] for i, f in found.items()}
    return ordered, errors


def check_content(content: Content) -> list[str]:
    errors = [
        "research.json: a paper cannot use the reserved id 'thesis'"
        for p in content.research.papers
        if p.id == "thesis"
    ]
    link_ids = {x.id for x in content.site.links}
    errors += [
        f"research.json: profile link '{i}' is not in site.json"
        for i in content.research.profile_links
        if i not in link_ids
    ]
    return errors


def build(root: Path, out: Path, *, dev: bool = False) -> list[str]:
    content = load_content(root / "content")
    default = content.site.default_language

    translations: dict[str, Translation] = {}
    for path in sorted((root / "translations").glob("*.json")):
        translations[path.stem] = load_json(path, TypeAdapter(Translation))
    if default not in translations:
        raise BuildError(f"default language '{default}' has no translation file")

    errors = check_content(content)
    paper_files, file_errors = find_paper_files(content, root)
    errors += file_errors
    for code, tr in translations.items():
        errors += check_consistency(content, code, tr)
    if errors:
        raise BuildError("\n".join(errors))

    env = Environment(
        loader=FileSystemLoader(root / "templates"),
        autoescape=True,
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )
    env.filters["md"] = markup
    env.filters["date_range"] = date_range

    pages = available_pages(content)
    base = content.site.site_url.rstrip("/")

    if out.exists():
        shutil.rmtree(out)
    shutil.copytree(root / "static", out, ignore=shutil.ignore_patterns(".gitkeep"))

    urls: list[str] = []
    for code, tr in translations.items():
        for page in pages:
            nav = [
                NavItem(key, getattr(tr.ui, key), page_url(key, code, default), key == page)
                for key in pages
            ]
            langs = [
                LangLink(c, t.lang_name, t.html_lang, page_url(page, c, default))
                for c, t in translations.items()
            ]
            title = (
                tr.page_title
                if page == "home"
                else f"{getattr(tr.ui, page)} {EN_DASH} {content.site.name}"
            )
            html = env.get_template(f"{page}.html.j2").render(
                data=content,
                tr=tr,
                lang=next(x for x in langs if x.code == code),
                langs=langs,
                default=default,
                default_url=page_url(page, default, default),
                nav=nav,
                page=page,
                page_title=title,
                paper_files=paper_files,
                dev=dev,
            )
            url = page_url(page, code, default)
            urls.append(url)
            target = out / url.strip("/") / "index.html"
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(html, encoding="utf-8")

    sitemap = "\n".join(
        [
            '<?xml version="1.0" encoding="UTF-8"?>',
            '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
            *[f"  <url><loc>{base}{u}</loc></url>" for u in urls],
            "</urlset>",
            "",
        ]
    )
    (out / "sitemap.xml").write_text(sitemap, encoding="utf-8")
    robots = f"User-agent: *\nAllow: /\nSitemap: {base}/sitemap.xml\n"
    (out / "robots.txt").write_text(robots, encoding="utf-8")
    return list(translations)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build the atesab.fr static site")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root")
    parser.add_argument("--out", type=Path, default=None, help="output dir (default: <root>/dist)")
    args = parser.parse_args()
    root: Path = args.root
    out: Path = args.out or root / "dist"
    try:
        codes = build(root, out)
    except BuildError as exc:
        print(f"Build failed:\n{exc}", file=sys.stderr)
        sys.exit(1)
    print(f"Built {len(codes)} language(s) ({', '.join(codes)}) into {out}")
