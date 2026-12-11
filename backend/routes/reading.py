from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from database.mongodb import workspace_collection
from services.paper_service import search_in_pages
from services.reading_service import build_progress, get_section_completion
from utils import files
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace, owned_by

router = APIRouter(prefix="/reading", tags=["Reading"])


@router.post("/progress")
async def update_reading_progress(
    paper_id: str = Query(...),
    workspace_id: str = Query(...),
    page: int = Query(..., ge=1),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    total_pages = paper.get("pages", 0)
    if page > total_pages:
        raise HTTPException(status_code=400, detail=f"This paper has {total_pages} pages")

    saved = {"current_page": page, "last_read": datetime.now(timezone.utc).isoformat()}
    changes = {"papers.$.progress": saved}
    # Opening a paper marks it as being read, and reaching the end marks it done.
    # A paper already marked done stays done.
    if paper.get("status", "to_read") != "done":
        changes["papers.$.status"] = "done" if page == total_pages else "reading"
    await workspace_collection.update_one(
        {**owned_by(workspace_id, current_user), "papers.file_id": paper_id}, {"$set": changes}
    )
    return {
        "message": "Progress updated",
        "progress": build_progress(saved, total_pages),
        "sections": get_section_completion(paper.get("sections", []), page, total_pages),
    }


@router.get("/progress/{paper_id}")
async def get_reading_progress(
    paper_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    total_pages = paper.get("pages", 0)
    progress = build_progress(paper.get("progress"), total_pages)
    return {
        "progress": progress,
        "sections": get_section_completion(
            paper.get("sections", []), progress["current_page"], total_pages
        ),
    }


@router.get("/search/{paper_id}")
async def search_paper(
    paper_id: str,
    query: str = Query(..., min_length=1),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    texts = await files.page_texts([paper])
    results = search_in_pages(texts.get(paper_id, []), query)
    return {"query": query, "total_results": len(results), "results": results}
