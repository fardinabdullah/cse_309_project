import logging
import os
import re
import uuid
from collections import Counter
from datetime import datetime
from urllib.parse import quote

import httpx
import pdfplumber
from fastapi import HTTPException

logger = logging.getLogger(__name__)

SECTION_KEYWORDS = (
    "abstract", "introduction", "background", "methods", "methodology",
    "results", "discussion", "conclusion", "references", "acknowledgment",
)
JOURNAL_KEYWORDS = ("journal", "proceedings", "transactions", "review", "nature", "science")


def extract_metadata_from_pdf(file_path: str) -> dict:
    """Make a best guess at the title, authors, year, journal and sections."""
    metadata = {
        "title": "Unknown", "authors": "Unknown", "year": "Unknown",
        "journal": "Unknown", "pages": 0, "sections": [],
    }
    try:
        with pdfplumber.open(file_path) as pdf:
            pages = [page.extract_text() or "" for page in pdf.pages]
    except Exception:
        logger.exception("Could not read PDF")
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
            heading = re.sub(r"^[\dIVX]+[.)]?\s+", "", line.strip())
            keyword = next((k for k in SECTION_KEYWORDS if heading.lower().startswith(k)), None)
            if keyword and keyword not in seen and len(heading) < 50:
                seen.add(keyword)
                sections.append({"name": heading, "start_page": number})
    return sections


def search_in_pdf(file_path: str, query: str) -> list[dict]:
    results = []
    try:
        with pdfplumber.open(file_path) as pdf:
            for number, page in enumerate(pdf.pages, start=1):
                for line in (page.extract_text() or "").split("\n"):
                    if query.lower() in line.lower():
                        results.append({"page": number, "text": line.strip()})
    except Exception:
        logger.exception("Could not search PDF")
    return results


def search_across_papers(papers: list[dict], query: str) -> list[dict]:
    results = []
    for paper in papers:
        path = paper.get("file_path")
        matches = search_in_pdf(path, query) if path and os.path.exists(path) else []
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
        "file_path": None,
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
    }
