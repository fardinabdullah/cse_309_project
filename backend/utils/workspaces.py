from bson import ObjectId
from fastapi import HTTPException

from database.mongodb import workspace_collection


def owned_by(workspace_id: str, user: dict) -> dict:
    """Build the query for a workspace that belongs to this user."""
    if not ObjectId.is_valid(workspace_id):
        raise HTTPException(status_code=404, detail="Workspace not found")
    return {"_id": ObjectId(workspace_id), "owner_id": user["user_id"]}


async def get_owned_workspace(workspace_id: str, user: dict) -> dict:
    workspace = await workspace_collection.find_one(owned_by(workspace_id, user))
    if not workspace:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return workspace


def find_item(items: list, file_id: str, label: str) -> dict:
    for item in items:
        if item.get("file_id") == file_id:
            return item
    raise HTTPException(status_code=404, detail=f"{label} not found")
