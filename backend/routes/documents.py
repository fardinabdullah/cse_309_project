from typing import List
from urllib.parse import quote

from fastapi import APIRouter, Depends, File, Form, Query, UploadFile
from fastapi.responses import Response

from database.mongodb import workspace_collection
from services.document_service import build_document, get_document_stats, get_recent_versions
from utils import files
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace, owned_by

router = APIRouter(prefix="/documents", tags=["Documents"])


@router.post("/upload")
async def upload_document(
    file: UploadFile = File(...),
    workspace_id: str = Form(...),
    name: str = Form(None),
    description: str = Form(""),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    content = await files.read_upload(file)
    fresh, _ = await files.accept_new([(content, file.filename)], workspace.get("documents", []),
                                      current_user["user_id"])
    if not fresh:
        raise files.already_added(file.filename)
    document = await build_document(content, file.filename, current_user["user_id"], name, description)
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$push": {"documents": document}}
    )
    return {"message": "Document uploaded successfully", "document": document}


@router.post("/upload/bulk")
async def bulk_upload_documents(
    uploads: List[UploadFile] = File(..., alias="files"),
    workspace_id: str = Form(...),
    current_user=Depends(get_current_user),
):
    files.check_count(uploads)
    workspace = await get_owned_workspace(workspace_id, current_user)
    contents = [(await files.read_upload(f), f.filename) for f in uploads]
    fresh, skipped = await files.accept_new(contents, workspace.get("documents", []),
                                            current_user["user_id"])
    documents = [await build_document(c, name, current_user["user_id"]) for c, name in fresh]
    if documents:
        await workspace_collection.update_one(
            owned_by(workspace_id, current_user), {"$push": {"documents": {"$each": documents}}}
        )
    message = f"Uploaded {len(documents)} documents"
    if skipped:
        message += f". Skipped {len(skipped)} already in this workspace: {', '.join(skipped)}"
    return {"message": message, "documents": documents, "skipped": skipped}


@router.get("/{workspace_id}")
async def get_documents(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    return workspace.get("documents", [])


@router.get("/view/{document_id}")
async def view_document(
    document_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    document = find_item(workspace.get("documents", []), document_id, "Document")
    media_type = files.media_type(document["filename"])
    # Types that are safe to show open in the browser; the rest download
    disposition = "inline" if media_type != "application/octet-stream" else "attachment"
    return Response(
        await files.load(document),
        media_type=media_type,
        headers={"Content-Disposition": f"{disposition}; filename*=UTF-8''{quote(document['filename'])}"},
    )


@router.delete("/{document_id}")
async def delete_document(
    document_id: str,
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    document = find_item(workspace.get("documents", []), document_id, "Document")
    await workspace_collection.update_one(
        owned_by(workspace_id, current_user), {"$pull": {"documents": {"file_id": document_id}}}
    )
    await files.remove([document])
    return {"message": "Document deleted successfully"}


@router.get("/dashboard/{workspace_id}")
async def get_document_dashboard(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    documents = workspace.get("documents", [])
    return {"stats": get_document_stats(documents), "recent_versions": get_recent_versions(documents)}
