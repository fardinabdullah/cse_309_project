from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.concurrency import run_in_threadpool

from database.mongodb import workspace_collection
from services.paper_service import search_in_pdf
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
    await workspace_collection.update_one(
        {**owned_by(workspace_id, current_user), "papers.file_id": paper_id},
        {"$set": {"papers.$.progress": saved}},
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
    results = await run_in_threadpool(search_in_pdf, files.existing_path(paper), query)
    return {"query": query, "total_results": len(results), "results": results}
