from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Query

from services.topic_service import add_topic, get_topics_by_category, move_topic
from utils.auth_dependency import get_current_user
from utils.workspaces import find_item, get_owned_workspace

router = APIRouter(prefix="/topics", tags=["Topics"])

Category = Literal["hard", "moderate", "easy"]


@router.post("/add")
async def add_topic_endpoint(
    topic: str = Query(..., min_length=1, max_length=100),
    category: Category = Query(...),
    paper_id: str = Query(...),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    workspace = await get_owned_workspace(workspace_id, current_user)
    paper = find_item(workspace.get("papers", []), paper_id, "Paper")
    await add_topic(workspace_id, topic.strip(), category, paper)
    return {"message": f"Topic '{topic}' marked as {category}"}


@router.post("/move")
async def move_topic_endpoint(
    topic: str = Query(...),
    to_category: Category = Query(...),
    workspace_id: str = Query(...),
    current_user=Depends(get_current_user),
):
    await get_owned_workspace(workspace_id, current_user)
    if not await move_topic(workspace_id, topic, to_category):
        raise HTTPException(status_code=404, detail=f"Topic '{topic}' not found")
    return {"message": f"Topic '{topic}' moved to {to_category}"}


@router.get("/all")
async def get_all_topics(workspace_id: str = Query(...), current_user=Depends(get_current_user)):
    await get_owned_workspace(workspace_id, current_user)
    return await get_topics_by_category(workspace_id)
