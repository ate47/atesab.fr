"""Typed models for the language-neutral data and the per-language translations."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated

from pydantic import BaseModel, ConfigDict, StringConstraints


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- content/*.json: everything that does not depend on the language -------------------------


class LinkData(_Strict):
    id: str
    url: str


class ExperienceData(_Strict):
    id: str
    company: str
    company_url: str | None = None
    start: str  # YYYY-MM
    end: str | None = None  # YYYY-MM, None = ongoing
    tech: list[str] = []


class ExtraLink(_Strict):
    label: str  # e.g. "DOI", "CurseForge" (not translated)
    url: str


class ProjectData(_Strict):
    id: str
    name: str  # proper noun, not translated
    url: str | None = None  # repository, links the name
    links: list[ExtraLink] = []
    tech: list[str] = []


class ProjectGroupData(_Strict):
    id: str
    projects: list[ProjectData]


class EducationData(_Strict):
    id: str
    school: str
    start: str  # YYYY
    end: str | None = None
    links: list[ExtraLink] = []


class SkillGroupData(_Strict):
    id: str


class PaperData(_Strict):
    """Titles, venues and authors are never translated."""

    id: str
    title: str
    authors: list[str]
    venue: str
    year: str
    links: list[ExtraLink] = []  # extra links shown next to the files found in static/papers/
    lang: str = "en"  # language of the title, for lang=""


class ThesisData(_Strict):
    """The thesis document is static/papers/thesis.pdf (shown if the file exists)."""

    title: str  # not translated
    year: str | None = None
    lang: str = "en"


class ResearchData(_Strict):
    profile_links: list[str]  # ids of entries of site.json "links" (Google Scholar, ORCID)
    thesis: ThesisData | None = None
    papers: list[PaperData]


class SiteData(_Strict):
    default_language: str
    site_url: str
    repo_url: str
    name: str
    email: str
    location: str | None = None  # shown on the home page
    location_url: str | None = None  # makes the location a link (OpenStreetMap)
    photo: str | None = None  # path of a file of static/, e.g. /images/profile.webp
    links: list[LinkData] = []


# tag name -> colour of its dot (GitHub language colours)
TagColors = dict[str, Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]]


@dataclass(frozen=True)
class Content:
    """Everything loaded from content/."""

    site: SiteData
    experience: list[ExperienceData]
    projects: list[ProjectGroupData]
    education: list[EducationData]
    skills: list[SkillGroupData]
    research: ResearchData
    tag_colors: TagColors


# --- translations/<code>.json: every user-visible string ----------------------------------------


class UiText(_Strict):
    thesis: str
    publications: str
    pdf: str
    presentation: str
    poster: str
    home: str
    research: str
    menu: str
    experience: str
    projects: str
    education: str
    skills: str
    languages: str
    contact: str
    present: str
    skip_to_content: str
    switch_language: str
    footer: str  # must contain {link}, replaced by the link to the repository
    footer_link: str  # label of that link
    legal: str  # title of the legal notice page, linked from the footer


class ExperienceText(_Strict):
    title: str
    location: str
    description: str  # supports **bold**


class ProjectText(_Strict):
    description: str


class EducationText(_Strict):
    degree: str
    location: str
    description: str  # supports **bold**


class SkillText(_Strict):
    label: str
    text: str  # supports **bold**


class SpokenLanguage(_Strict):
    name: str
    level: str
    code: str | None = None  # language code of the flag (fr, en), if any


class ResearchText(_Strict):
    intro: str  # supports **bold**
    thesis_note: str  # status of the thesis document (e.g. unfinished draft)


class LegalSection(_Strict):
    title: str
    paragraphs: list[str]  # support **bold** and {email}
    links: list[ExtraLink] = []


class LegalText(_Strict):
    websites: str  # the websites covered by the notice
    sections: list[LegalSection]


class Translation(_Strict):
    lang_name: str  # shown in the language switcher, in its own language
    html_lang: str  # value of <html lang>, e.g. "fr"
    page_title: str
    description: str  # meta description
    headline: str  # job title under the name
    summary: str  # supports **bold**
    ui: UiText
    links: dict[str, str]  # link id -> label
    experience: dict[str, ExperienceText]
    research: ResearchText
    project_groups: dict[str, str]  # group id -> title
    projects: dict[str, ProjectText]
    education: dict[str, EducationText]
    skills: dict[str, SkillText]
    spoken_languages: list[SpokenLanguage]
    legal: LegalText
