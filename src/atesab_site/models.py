"""Typed models for the language-neutral data and the per-language translations."""

from __future__ import annotations

from dataclasses import dataclass

from pydantic import BaseModel, ConfigDict


class _Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)


# --- content/*.json: everything that does not depend on the language -------------------------


class LinkData(_Strict):
    id: str
    url: str


class ExperienceData(_Strict):
    id: str
    company: str
    start: str  # YYYY-MM
    end: str | None = None  # YYYY-MM, None = ongoing
    tech: list[str] = []


class ProjectData(_Strict):
    id: str
    url: str | None = None
    tech: list[str] = []


class EducationData(_Strict):
    id: str
    school: str
    start: str  # YYYY
    end: str | None = None


class SkillGroupData(_Strict):
    id: str


class PaperLink(_Strict):
    label: str  # e.g. "DOI", "Code", "Slides" (not translated)
    url: str


class PaperData(_Strict):
    """Titles, venues and authors are never translated."""

    id: str
    title: str
    authors: list[str]
    venue: str
    year: str
    url: str | None = None  # title link (e.g. Google Scholar entry); falls back to {id}.pdf
    links: list[PaperLink] = []  # extra links shown next to the files found in static/papers/
    lang: str = "en"  # language of the title, for lang=""


class ThesisData(_Strict):
    """The thesis document is static/papers/thesis.pdf (shown if the file exists)."""

    title: str  # not translated
    year: str | None = None
    lang: str = "en"


class ResearchData(_Strict):
    profile_link: str  # id of an entry of site.json "links" (Google Scholar)
    thesis: ThesisData | None = None
    papers: list[PaperData]


class SiteData(_Strict):
    default_language: str
    site_url: str
    name: str
    email: str
    links: list[LinkData] = []


@dataclass(frozen=True)
class Content:
    """Everything loaded from content/."""

    site: SiteData
    experience: list[ExperienceData]
    projects: list[ProjectData]
    education: list[EducationData]
    skills: list[SkillGroupData]
    research: ResearchData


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
    scholar_cta: str
    experience: str
    projects: str
    education: str
    skills: str
    languages: str
    contact: str
    present: str
    skip_to_content: str
    switch_language: str
    footer: str


class ExperienceText(_Strict):
    title: str
    location: str
    description: str  # supports **bold**


class ProjectText(_Strict):
    name: str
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


class ResearchText(_Strict):
    intro: str  # supports **bold**
    thesis_note: str  # status of the thesis document (e.g. unfinished draft)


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
    projects: dict[str, ProjectText]
    education: dict[str, EducationText]
    skills: dict[str, SkillText]
    spoken_languages: list[SpokenLanguage]
