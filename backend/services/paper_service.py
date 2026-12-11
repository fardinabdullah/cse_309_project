import logging
import re
import uuid
import xml.etree.ElementTree as ET
from collections import Counter
from datetime import datetime
from urllib.parse import quote

import httpx
import pypdfium2 as pdfium
from fastapi import HTTPException

logger = logging.getLogger(__name__)

SECTION_KEYWORDS = (
    "abstract", "introduction", "background", "methods", "methodology",
    "results", "discussion", "conclusion", "references", "acknowledgment",
)
JOURNAL_KEYWORDS = ("journal", "proceedings", "transactions", "review", "nature", "science")


def read_pages(content: bytes) -> list[str]:
    """The text of each page. pdfium is fast and light enough for a 512 MB server:
    a 55-page paper takes under a second and about 40 MB."""
    try:
        pdf = pdfium.PdfDocument(content)
    except Exception:
        logger.exception("Could not read PDF")
        return []
    pages = []
    try:
        for index in range(len(pdf)):
            page = pdf[index]
            try:
                text_page = page.get_textpage()
                pages.append(text_page.get_text_range().replace("\r\n", "\n").replace("\r", "\n"))
                text_page.close()
            except Exception:
                logger.exception("Could not read page %s", index + 1)
                pages.append("")
            finally:
                page.close()
    finally:
        pdf.close()
    return pages


def extract_metadata(pages: list[str]) -> dict:
    """Make a best guess at the title, authors, year, journal and sections."""
    metadata = {
        "title": "Unknown", "authors": "Unknown", "year": "Unknown",
        "journal": "Unknown", "pages": 0, "sections": [],
    }
    if not pages:
        return metadata

    first_page = pages[0] if pages else ""
    metadata.update(
        pages=len(pages),
        title=extract_title(first_page),
        authors=extract_authors(first_page),
        year=extract_year(first_page),
        journal=extract_journal(first_page),
        sections=extract_sections(pages),
    )
    return metadata


def extract_title(text: str) -> str:
    lines = [line.strip() for line in text.split("\n") if line.strip()]
    for line in lines[:20]:
        if 20 < len(line) < 200:
            return line[:150]
    return lines[0][:100] if lines else "Unknown"


def extract_authors(text: str) -> str:
    # Skip the first line, which is usually the title
    for line in text.split("\n")[1:30]:
        names = re.findall(r"[A-Z][a-z]+ [A-Z][a-z]+|[A-Z][a-z]+, ?[A-Z]\.", line)
        if names:
            return ", ".join(names[:5])
    return "Unknown"


def extract_year(text: str) -> str:
    years = [int(y) for y in re.findall(r"\b(?:19|20)\d{2}\b", text)]
    years = [y for y in years if y <= datetime.now().year]
    return str(max(years)) if years else "Unknown"


def extract_journal(text: str) -> str:
    for line in text.split("\n"):
        if any(re.search(rf"\b{word}\b", line, re.IGNORECASE) for word in JOURNAL_KEYWORDS):
            return line.strip()[:100]
    return "Unknown"


def extract_sections(pages: list[str]) -> list[dict]:
    """Find section headings and the page each one starts on."""
    sections, seen = [], set()
    for number, text in enumerate(pages, start=1):
        for line in text.split("\n"):
            # Allow numbered headings such as "2. Methods"
            heading = re.sub(r"^(?:[\dIVX]+[.)]\s*|[\dIVX]+\s+)", "", line.strip())
            # In two-column papers a heading such as "1. INTRODUCTION" can share its line
            # with text from the other column, so keep only its capitalised words
            capitals = re.match(r"(?:[A-Z][A-Z&-]+(?:\s+|$))+", heading)
            if capitals and heading != line.strip():
                heading = capitals.group().strip()
            # A heading is short, capitalised and doesn't end like a sentence.
            # A line ending in a page number is a table-of-contents entry, not the section.
            if (not heading or not heading[0].isupper() or len(heading) > 50
                    or len(heading.split()) > 6 or heading[-1] in ".,;"
                    or re.search(r"\s\d+$", heading)):
                continue
            keyword = next((k for k in SECTION_KEYWORDS if heading.lower().startswith(k)), None)
            if keyword and keyword not in seen:
                seen.add(keyword)
                sections.append({"name": heading, "start_page": number})
    return sections


def search_in_pages(pages: list[str], query: str) -> list[dict]:
    query = query.lower()
    return [
        {"page": number, "text": line.strip()}
        for number, text in enumerate(pages, start=1)
        for line in text.split("\n")
        if query in line.lower()
    ]


def search_across_papers(papers: list[dict], texts: dict, query: str) -> list[dict]:
    results = []
    for paper in papers:
        matches = search_in_pages(texts.get(paper["file_id"], []), query)
        if matches:
            results.append({
                "paper_title": paper.get("title", "Unknown"),
                "paper_id": paper["file_id"],
                "matches": matches,
            })
    return results


async def fetch_doi_metadata(doi: str) -> dict:
    """Look up a paper's details on Crossref. The PDF itself is not downloaded."""
    doi = re.sub(r"^(https?://(dx\.)?doi\.org/|doi:)", "", doi.strip(), flags=re.IGNORECASE)
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            response = await client.get(f"https://api.crossref.org/works/{quote(doi, safe='')}")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="Crossref did not respond. Try again later.")
    if response.status_code == 404:
        raise HTTPException(status_code=404, detail="DOI not found")
    if response.status_code != 200:
        raise HTTPException(status_code=502, detail="Crossref returned an error. Try again later.")

    item = response.json().get("message", {})
    authors = [a.get("family") or a.get("name", "") for a in item.get("author", [])[:5]]
    year = (item.get("issued", {}).get("date-parts") or [[None]])[0][0]
    return {
        "file_id": str(uuid.uuid4()),
        "filename": None,
        "has_file": False,
        "doi": doi,
        "title": (item.get("title") or ["Unknown"])[0],
        "authors": ", ".join(filter(None, authors)) or "Unknown",
        "year": str(year) if year else "Unknown",
        "journal": (item.get("container-title") or ["Unknown"])[0],
        "pages": 0,
        "sections": [],
    }


def calculate_dashboard_stats(papers: list[dict]) -> dict:
    authors = Counter(
        paper["authors"].split(",")[0].strip()
        for paper in papers
        if paper.get("authors", "Unknown") != "Unknown"
    )
    return {
        "total_papers": len(papers),
        "papers_by_year": dict(Counter(str(p.get("year", "Unknown")) for p in papers)),
        "top_authors": authors.most_common(5),
        "by_status": dict(Counter(p.get("status", "to_read") for p in papers)),
    }


ARXIV_ID = re.compile(r"(\d{4}\.\d{4,5}|[a-z\-]+(?:\.[A-Z]{2})?/\d{7})(v\d+)?", re.IGNORECASE)
ATOM = {"a": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}
# arXiv asks automated clients to name themselves
ARXIV_HEADERS = {"User-Agent": "SmartWorkspaceManager/1.0 (research paper organiser)"}


def parse_arxiv_id(text: str) -> str:
    """Accept an id, an "arXiv:" id or an abs/pdf link, with or without a version."""
    text = re.sub(r"^arxiv:\s*", "", text.strip(), flags=re.IGNORECASE)
    match = ARXIV_ID.search(text)
    if not match:
        raise HTTPException(status_code=400, detail="That doesn't look like an arXiv id, such as 2311.12098")
    return match.group(1) + (match.group(2) or "")


def parse_arxiv_entry(entry: ET.Element, arxiv_id: str | None = None) -> dict:
    def text(path):
        found = entry.find(path, ATOM)
        return " ".join(found.text.split()) if found is not None and found.text else ""

    authors = [" ".join(a.text.split()) for a in entry.findall("a:author/a:name", ATOM)]
    if len(authors) > 5:
        authors = authors[:5] + ["et al."]
    # The entry id is a link such as http://arxiv.org/abs/2311.12098v2
    arxiv_id = arxiv_id or re.sub(r"v\d+$", "", text("a:id").split("/abs/")[-1])
    category = entry.find("arxiv:primary_category", ATOM)
    details = {
        "title": text("a:title"),
        "authors": ", ".join(authors) or "Unknown",
        "year": text("a:published")[:4] or "Unknown",
        "journal": text("arxiv:journal_ref") or f"arXiv:{arxiv_id}" + (
            f" [{category.get('term')}]" if category is not None else ""),
        "arxiv_id": arxiv_id,
        "abstract": text("a:summary"),
    }
    if text("arxiv:doi"):
        details["doi"] = text("arxiv:doi")
    return details


async def search_arxiv(query: str, limit: int = 10) -> list[dict]:
    """Find papers on arXiv whose title, abstract or authors match the words."""
    words = " AND ".join(f"all:{word}" for word in re.findall(r"[\w-]+", query)[:8])
    if not words:
        raise HTTPException(status_code=400, detail="Type some words to search for")
    try:
        async with httpx.AsyncClient(timeout=30, headers=ARXIV_HEADERS) as client:
            response = await client.get("https://export.arxiv.org/api/query", params={
                "search_query": words, "max_results": limit, "sortBy": "relevance"})
        root = ET.fromstring(response.text)
    except (httpx.HTTPError, ET.ParseError):
        raise HTTPException(status_code=502, detail="arXiv did not respond. Try again later.")
    return [parse_arxiv_entry(entry) for entry in root.findall("a:entry", ATOM)
            if entry.find("a:title", ATOM) is not None]


async def fetch_arxiv(arxiv_id: str) -> tuple[dict, bytes]:
    """Get a paper's details from the arXiv API, and its PDF."""
    try:
        async with httpx.AsyncClient(timeout=30, follow_redirects=True, headers=ARXIV_HEADERS) as client:
            feed = await client.get("https://export.arxiv.org/api/query", params={"id_list": arxiv_id})
            entry = ET.fromstring(feed.text).find("a:entry", ATOM) if feed.status_code == 200 else None
            if entry is None or entry.find("a:title", ATOM) is None:
                raise HTTPException(status_code=404, detail="arXiv has no paper with that id")
            pdf = await client.get(f"https://arxiv.org/pdf/{arxiv_id}")
    except httpx.HTTPError:
        raise HTTPException(status_code=502, detail="arXiv did not respond. Try again later.")
    if pdf.status_code != 200 or b"%PDF-" not in pdf.content[:1024]:
        raise HTTPException(status_code=502, detail="Could not download the PDF from arXiv")

    details = parse_arxiv_entry(entry, arxiv_id)
    return details, pdf.content
