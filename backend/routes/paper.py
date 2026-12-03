from datetime import datetime, timezone
from typing import List

from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile
from fastapi.concurrency import run_in_threadpool
from fastapi.responses import FileResponse

from database.mongodb import topic_collection, workspace_collection
from services.paper_service import (
    calculate_dashboard_stats,
    extract_metadata_from_pdf,
    fetch_doi_metadata,
    search_across_papers,
)
from utils import files
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace, owned_by

router = APIRouter(prefix="/papers", tags=["Papers"])


async def read_pdf(file: UploadFile) -> bytes:
    content = await files.read_upload(file)
    if b"%PDF-" not in content[:1024]:
        raise HTTPException(status_code=400, detail=f"{file.filename} is not a PDF")
    return content


async def build_paper(content: bytes, filename: str, user_id: str) -> dict:
    stored = files.store(content, filename)
    metadata = await run_in_threadpool(extract_metadata_from_pdf, stored["file_path"])
    return {
        **stored,
        **metadata,
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "uploaded_by": user_id,
    }


@router.post("/upload")
async def upload_paper(
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    await get_owned_workspace(workspace_id, current_user)
    paper = await build_paper(await read_pdf(file), file.filename, current_user["user_id"])
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$push": {"papers": paper}}
    )
    return {"message": "Paper uploaded successfully", "paper": paper}


@router.post("/upload/bulk")
async def bulk_upload_papers(
    uploads: List[UploadFile] = File(..., alias="files"),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    await get_owned_workspace(workspace_id, current_user)
    contents = [(await read_pdf(f), f.filename) for f in uploads]
    papers = [await build_paper(c, name, current_user["user_id"]) for c, name in contents]
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$push": {"papers": {"$each": papers}}}
    )
    return {"message": f"Uploaded {len(papers)} papers", "papers": papers}


@router.post("/import/doi")
async def import_from_doi(
    doi: str = Form(...),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    await get_owned_workspace(workspace_id, current_user)
    paper = {
        **await fetch_doi_metadata(doi),
        "uploaded_at": datetime.now(timezone.utc).isoformat(),
        "uploaded_by": current_user["user_id"],
    }
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$push": {"papers": paper}}
    )
    return {"message": "Paper imported from DOI", "paper": paper}


@router.get("/search")
async def search_papers(
    query: str = Query(..., min_length=1),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    results = await run_in_threadpool(search_across_papers, workspace.get("papers", []), query)
    return {"query": query, "total_results": len(results), "results": results}


@router.get("/view/{paper_id}")
async def view_paper(
    paper_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    return FileResponse(
        files.existing_path(paper), media_type="application/pdf", filename=paper["filename"]
    )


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
    files.remove(paper)
    return {"message": "Paper deleted successfully", "deleted": True}


@router.get("/dashboard/{workspace_id}")
async def get_dashboard(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    return calculate_dashboard_stats(workspace.get("papers", []))
