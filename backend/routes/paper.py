import uuid
from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, Response, UploadFile
from fastapi.concurrency import run_in_threadpool

from database.mongodb import topic_collection, workspace_collection
from models.paper import NoteCreate, PaperUpdate
from services.paper_service import (
    calculate_dashboard_stats,
    extract_metadata,
    fetch_arxiv,
    fetch_doi_metadata,
    parse_arxiv_id,
    read_pages,
    search_across_papers,
    search_arxiv,
)
from utils import files
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace, owned_by

router = APIRouter(prefix="/papers", tags=["Papers"])

UNKNOWN = "Unknown"


def now() -> str:
    return datetime.now(timezone.utc).isoformat()


async def read_pdf(file: UploadFile) -> bytes:
    content = await files.read_upload(file)
    if b"%PDF-" not in content[:1024]:
        raise HTTPException(status_code=400, detail=f"{file.filename} is not a PDF")
    return content


async def build_paper(content: bytes, filename: str, user_id: str, known: dict | None = None) -> dict:
    """Store the PDF and its page text. Details in `known` replace the guessed ones."""
    pages = await run_in_threadpool(read_pages, content)
    metadata = extract_metadata(pages)
    metadata.update({k: v for k, v in (known or {}).items() if v})
    stored = await files.store(content, filename, user_id, pages)
    return {
        **stored,
        **metadata,
        "status": "to_read",
        "tags": [],
        "notes": [],
        "uploaded_at": now(),
        "uploaded_by": user_id,
    }


async def add_papers(workspace_id: str, user: dict, papers: list[dict]) -> None:
    await workspace_collection.update_one(
        owned_by(workspace_id, user), {"$push": {"papers": {"$each": papers}}}
    )


@router.post("/upload")
async def upload_paper(
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    fresh, _ = await files.accept_new([(await read_pdf(file), file.filename)],
                                      workspace.get("papers", []), current_user["user_id"])
    if not fresh:
        raise files.already_added(file.filename)
    paper = await build_paper(*fresh[0], current_user["user_id"])
    await add_papers(workspace_id, current_user, [paper])
    return {"message": "Paper uploaded successfully", "paper": paper}


@router.post("/upload/bulk")
async def bulk_upload_papers(
    uploads: List[UploadFile] = File(..., alias="files"),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    files.check_count(uploads)
    workspace = await get_owned_workspace(workspace_id, current_user)
    contents = [(await read_pdf(f), f.filename) for f in uploads]
    fresh, skipped = await files.accept_new(contents, workspace.get("papers", []), current_user["user_id"])
    papers = [await build_paper(c, name, current_user["user_id"]) for c, name in fresh]
    if papers:
        await add_papers(workspace_id, current_user, papers)
    message = f"Uploaded {len(papers)} papers"
    if skipped:
        message += f". Skipped {len(skipped)} already in this workspace: {', '.join(skipped)}"
    return {"message": message, "papers": papers, "skipped": skipped}


def check_not_already_added(workspace: dict, field: str, value: str) -> None:
    if any((p.get(field) or "").lower() == value.lower() for p in workspace.get("papers", [])):
        raise HTTPException(status_code=409, detail="This paper is already in the workspace")


@router.post("/import/arxiv")
async def import_from_arxiv(
    arxiv_id: str = Form(...),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    arxiv_id = parse_arxiv_id(arxiv_id)
    check_not_already_added(workspace, "arxiv_id", arxiv_id)
    details, content = await fetch_arxiv(arxiv_id)
    files.check_size(content)
    filename = f"{arxiv_id.replace('/', '_')}.pdf"
    fresh, _ = await files.accept_new([(content, filename)], workspace.get("papers", []),
                                      current_user["user_id"])
    if not fresh:
        raise files.already_added(filename)
    paper = await build_paper(content, filename, current_user["user_id"], details)
    await add_papers(workspace_id, current_user, [paper])
    return {"message": "Paper imported from arXiv", "paper": paper}


@router.post("/import/doi")
async def import_from_doi(
    doi: str = Form(...),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    details = await fetch_doi_metadata(doi)
    check_not_already_added(workspace, "doi", details["doi"])
    paper = {**details, "status": "to_read", "tags": [], "notes": [],
             "uploaded_at": now(), "uploaded_by": current_user["user_id"]}
    await add_papers(workspace_id, current_user, [paper])
    return {"message": "Paper imported from DOI", "paper": paper}


@router.get("/search")
async def search_papers(
    query: str = Query(..., min_length=1),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    papers = workspace.get("papers", [])
    results = search_across_papers(papers, await files.page_texts(papers), query)
    return {"query": query, "total_results": len(results), "results": results}


@router.get("/view/{paper_id}")
async def view_paper(
    paper_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    return Response(
        await files.load(paper),
        media_type="application/pdf",
        headers={"Content-Disposition": "inline"},
    )


def paper_query(workspace_id: str, user: dict, paper_id: str) -> dict:
    return {**owned_by(workspace_id, user), "papers.file_id": paper_id}


@router.patch("/{paper_id}")
async def update_paper(
    paper_id: str,
    changes: PaperUpdate,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    fields = changes.model_dump(exclude_none=True)
    for name in ("title", "authors", "year", "journal"):
        if name in fields:
            fields[name] = fields[name].strip() or UNKNOWN
    if "tags" in fields:
        # Keep the first spelling of each tag, ignoring case and blanks
        seen, tags = set(), []
        for tag in (t.strip()[:40] for t in fields["tags"]):
            if tag and tag.lower() not in seen:
                seen.add(tag.lower())
                tags.append(tag)
        fields["tags"] = tags
    if fields:
        await workspace_collection.update_one(
            paper_query(workspace_id, current_user, paper_id),
            {"$set": {f"papers.$.{name}": value for name, value in fields.items()}},
        )
    if "title" in fields:
        await topic_collection.update_many(
            {"workspace_id": workspace_id, "papers.id": paper_id},
            {"$set": {"papers.$.title": fields["title"]}},
        )
    return {"message": "Paper updated", "paper": {**paper, **fields}}


async def save_notes(workspace_id: str, user: dict, paper_id: str, notes: list[dict]) -> None:
    await workspace_collection.update_one(
        paper_query(workspace_id, user, paper_id), {"$set": {"papers.$.notes": notes}}
    )


@router.post("/{paper_id}/notes")
async def add_note(
    paper_id: str,
    note: NoteCreate,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    saved = {"id": str(uuid.uuid4()), "text": note.text.strip(), "page": note.page, "created_at": now()}
    await save_notes(workspace_id, current_user, paper_id, paper.get("notes", []) + [saved])
    return {"message": "Note saved", "note": saved}


@router.delete("/{paper_id}/notes/{note_id}")
async def delete_note(
    paper_id: str,
    note_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    notes = paper.get("notes", [])
    kept = [n for n in notes if n.get("id") != note_id]
    if len(kept) == len(notes):
        raise HTTPException(status_code=404, detail="Note not found")
    await save_notes(workspace_id, current_user, paper_id, kept)
    return {"message": "Note deleted"}


@router.delete("/{paper_id}")
async def delete_paper(
    paper_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$pull": {"papers": {"file_id": paper_id}}}
    )
    await topic_collection.update_many(
        {"workspace_id": workspace_id}, {"$pull": {"papers": {"id": paper_id}}}
    )
    await files.remove([paper])
    return {"message": "Paper deleted successfully", "deleted": True}


@router.get("/dashboard/{workspace_id}")
async def get_dashboard(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    return calculate_dashboard_stats(workspace.get("papers", []))


@router.get("/arxiv/search")
async def search_arxiv_papers(
    query: str = Query(..., min_length=2, max_length=200),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    added = {p.get("arxiv_id") for p in workspace.get("papers", []) if p.get("arxiv_id")}
    results = await search_arxiv(query)
    for result in results:
        result["already_added"] = result["arxiv_id"] in added
    return {"query": query, "results": results}
