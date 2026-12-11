"""Read-only links to a workspace, for a supervisor, a classmate or the public demo."""
import asyncio
import logging
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone

from bson import ObjectId
from fastapi import APIRouter, Depends, HTTPException, Response

from database.mongodb import user_collection, workspace_collection
from routes.paper import build_paper
from services.paper_service import fetch_arxiv
from utils import files
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Sharing"])

TOKEN = re.compile(r"^[A-Za-z0-9_-]{4,64}$")
DEMO = "demo"

# Only what a reader needs. File fingerprints, uploader ids and other internals stay private.
PAPER_FIELDS = ["file_id", "filename", "has_file", "title", "authors", "year", "journal",
                "abstract", "arxiv_id", "doi", "pages", "status", "tags", "favorite"]


@router.post("/workspaces/{workspace_id}/share")
async def share_workspace(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    token = workspace.get("share_token") or secrets.token_urlsafe(16)
    await workspace_collection.update_one({"_id": workspace["_id"]}, {"$set": {"share_token": token}})
    return {"share_token": token}


@router.delete("/workspaces/{workspace_id}/share")
async def stop_sharing(workspace_id: str, current_user=Depends(get_current_user)):
    workspace = await get_owned_workspace(workspace_id, current_user)
    await workspace_collection.update_one({"_id": workspace["_id"]}, {"$unset": {"share_token": ""}})
    return {"message": "The link no longer works"}


def public_paper(paper: dict) -> dict:
    shown = {field: paper[field] for field in PAPER_FIELDS if field in paper}
    shown["notes"] = [{"text": n.get("text"), "page": n.get("page")} for n in paper.get("notes", [])]
    if paper.get("progress"):
        shown["current_page"] = paper["progress"].get("current_page")
    return shown


async def find_shared(token: str) -> dict:
    if not TOKEN.match(token):
        raise HTTPException(status_code=404, detail="This link doesn't work. It may have been turned off.")
    if token == DEMO:
        return await demo_workspace()
    workspace = await workspace_collection.find_one({"share_token": token})
    if not workspace:
        raise HTTPException(status_code=404, detail="This link doesn't work. It may have been turned off.")
    return workspace


@router.get("/shared/{token}")
async def read_shared(token: str):
    workspace = await find_shared(token)
    owner = None
    if workspace.get("owner_id") != DEMO:
        user = await user_collection.find_one({"_id": _object_id(workspace["owner_id"])}, {"name": 1})
        owner = user.get("name") if user else None
    return {
        "name": workspace.get("name"),
        "description": workspace.get("description"),
        "owner": owner,
        "demo": workspace.get("owner_id") == DEMO,
        "papers": [public_paper(p) for p in workspace.get("papers", [])],
    }


@router.get("/shared/{token}/papers/{paper_id}")
async def read_shared_pdf(token: str, paper_id: str):
    workspace = await find_shared(token)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    return Response(await files.load(paper), media_type="application/pdf",
                    headers={"Content-Disposition": "inline"})


def _object_id(value: str):
    """User ids are stored as ObjectIds; anything else simply matches nothing."""
    return ObjectId(value) if ObjectId.is_valid(value) else value


# ---- The public demo: a sample reading list anyone can open without an account ----

def _note(text: str, page: int | None = None) -> dict:
    return {"id": str(uuid.uuid4()), "text": text, "page": page,
            "created_at": datetime.now(timezone.utc).isoformat()}


# Real papers. The notes only restate what each paper's abstract says.
DEMO_PAPERS = [
    {
        "arxiv_id": "astro-ph/9805201",
        "status": "done",
        "progress_page": "last",
        "tags": ["supernovae", "dark-energy"],
        "favorite": True,
        "notes": [
            ("Distant Type Ia supernovae look 10-15% farther away than expected in a "
             "low-density universe without a cosmological constant.", 1),
            ("Read alongside Perlmutter et al. (1999), which reached the same conclusion "
             "with an independent supernova sample.", None),
        ],
    },
    {
        "arxiv_id": "astro-ph/9812133",
        "status": "reading",
        "progress_page": 5,
        "tags": ["supernovae", "dark-energy"],
        "notes": [("42 high-redshift Type Ia supernovae; the fits favour a positive "
                   "cosmological constant.", 1)],
    },
    {
        "arxiv_id": "astro-ph/0207347",
        "status": "to_read",
        "tags": ["review", "dark-energy"],
        "notes": [("Review article: background on the cosmological constant and "
                   "dark energy models. Read after the two supernova papers.", None)],
    },
]

_demo_lock = asyncio.Lock()


async def demo_workspace() -> dict:
    """Return the demo workspace, building it from arXiv on first use."""
    workspace = await workspace_collection.find_one({"owner_id": DEMO, "share_token": DEMO})
    if workspace:
        return workspace
    async with _demo_lock:
        workspace = await workspace_collection.find_one({"owner_id": DEMO, "share_token": DEMO})
        if workspace:
            return workspace
        # Clear files left by an earlier attempt that stopped part-way
        await files.remove_owner(DEMO)
        try:
            papers = [await _demo_paper(spec, i) for i, spec in enumerate(DEMO_PAPERS)]
        except HTTPException:
            logger.exception("Could not build the demo workspace")
            raise HTTPException(status_code=503,
                                detail="The demo is being prepared. Please try again in a minute.")
        workspace = {
            "name": "Dark energy reading list (demo)",
            "description": "An example workspace: three papers on the discovery of the "
                           "accelerating universe, with reading progress, tags and notes.",
            "owner_id": DEMO,
            "share_token": DEMO,
            "papers": papers,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        await workspace_collection.insert_one(workspace)
        return workspace


async def _demo_paper(spec: dict, index: int) -> dict:
    details, content = await fetch_arxiv(spec["arxiv_id"])
    paper = await build_paper(content, f"{spec['arxiv_id'].replace('/', '_')}.pdf", DEMO, details)
    paper["status"] = spec["status"]
    paper["tags"] = spec["tags"]
    paper["favorite"] = spec.get("favorite", False)
    paper["notes"] = [_note(text, page) for text, page in spec["notes"]]
    page = spec.get("progress_page")
    if page:
        page = paper.get("pages", 1) if page == "last" else min(page, paper.get("pages", 1))
        paper["progress"] = {"current_page": page,
                             "last_read": (datetime.now(timezone.utc) - timedelta(days=index)).isoformat()}
    return paper
