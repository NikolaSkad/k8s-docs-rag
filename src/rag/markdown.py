"""Turns a Kubernetes docs page into clean sections."""

import re
from dataclasses import dataclass

import yaml

SKIPPED_HEADINGS = {"What's next"}
HEADING_NAMES = {
    "whatsnext": "What's next",
    "prerequisites": "Before you begin",
    "objectives": "Objectives",
    "cleanup": "Cleaning up",
    "synopsis": "Synopsis",
}


@dataclass(frozen=True)
class Section:
    title: str
    heading: str  # path like "Container states > Running", empty for the intro
    url: str
    text: str


def page_url(path: str) -> str:
    path = path.removesuffix(".md").removesuffix("_index").strip("/")
    return f"https://kubernetes.io/docs/{path}/"


def slugify(heading: str) -> str:
    heading = re.sub(r"[^\w\- ]", "", heading.lower())
    return heading.strip().replace(" ", "-")


def clean(text: str) -> str:
    text = re.sub(r"<!--.*?-->", "", text, flags=re.DOTALL)

    def tooltip(match: re.Match[str]) -> str:
        shown = re.search(r'text="([^"]*)"', match[0])
        term = re.search(r'term_id="([^"]*)"', match[0])
        if shown:
            return shown[1]
        return term[1].replace("-", " ") if term else ""

    def heading(match: re.Match[str]) -> str:
        return HEADING_NAMES.get(match[1], match[1])

    text = re.sub(r"\{\{[<%]\s*glossary_tooltip.*?[%>]\}\}", tooltip, text, flags=re.DOTALL)
    text = re.sub(r'\{\{%\s*heading "(\w+)"\s*%\}\}', heading, text)
    text = re.sub(r"\{\{[<%]\s*(note|caution|warning)\b.*?[%>]\}\}", _label, text)
    text = re.sub(r'\{\{[<%]\s*tab name="([^"]*)".*?[%>]\}\}', r"\1:", text)
    text = re.sub(r"\{\{[<%].*?[%>]\}\}", "", text, flags=re.DOTALL)

    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)
    text = re.sub(r"\[([^\]]+)\]\([^)\s]*(?:\s+\"[^\"]*\")?\)", r"\1", text)
    return re.sub(r"\n{3,}", "\n\n", text)


def _label(match: re.Match[str]) -> str:
    return f"{match[1].capitalize()}:"


def parse_page(path: str, raw: str) -> list[Section]:
    _, front_matter, body = raw.split("---\n", 2)
    title = str(yaml.safe_load(front_matter)["title"])
    url = page_url(path)

    sections: list[Section] = []
    parents: dict[int, str] = {}
    heading, anchor = "", ""
    lines: list[str] = []
    fence = ""

    def close_section() -> None:
        text = "\n".join(lines).strip()
        if text and not SKIPPED_HEADINGS & set(parents.values()):
            sections.append(Section(title, heading, url + anchor, text))

    for line in clean(body).splitlines():
        marker = re.match(r"\s*(```+|~~~+)", line)
        if marker and not fence:
            fence = marker[1]
        elif marker and line.strip() == fence:
            fence = ""

        match = None if fence else re.match(r"(#{2,6})\s+(.*)", line)
        if not match:
            lines.append(line)
            continue

        close_section()
        level, name = len(match[1]), match[2].strip()
        custom = re.search(r"\s*\{#([\w\-.]+)[^}]*\}\s*$", name)
        if custom:
            name = name[: custom.start()]
        parents = {lvl: text for lvl, text in parents.items() if lvl < level}
        parents[level] = name.replace("`", "")
        heading = " > ".join(parents.values())
        anchor = "#" + (custom[1] if custom else slugify(name))
        lines = []

    close_section()
    return sections
