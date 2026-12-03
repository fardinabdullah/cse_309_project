from datetime import datetime, timezone

from fastapi import HTTPException

from database.mongodb import topic_collection, workspace_collection
from utils import files
from utils.workspaces import get_owned_workspace, owned_by


async def _check_name_is_free(name, current_user, exclude_id=None):
    query = {"name": name, "owner_id": current_user["user_id"]}
    if exclude_id:
        query["_id"] = {"$ne": exclude_id}
    if await workspace_collection.find_one(query):
        raise HTTPException(
            status_code=400,
            detail=f"You already have a workspace named '{name}'. Please choose a different name.",
        )


async def create_workspace(data, current_user):
    await _check_name_is_free(data.name, current_user)
    workspace = {
        "name": data.name,
        "description": data.description,
        "owner_id": current_user["user_id"],
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await workspace_collection.insert_one(workspace)
    workspace["_id"] = str(result.inserted_id)
    return workspace


async def get_workspaces(current_user):
    workspaces = []
    async for workspace in workspace_collection.find({"owner_id": current_user["user_id"]}):
        workspace["_id"] = str(workspace["_id"])
        workspaces.append(workspace)
    return workspaces


async def get_workspace(workspace_id, current_user):
    workspace = await get_owned_workspace(workspace_id, current_user)
    workspace["_id"] = str(workspace["_id"])
    return workspace


async def update_workspace(workspace_id, data, current_user):
    query = owned_by(workspace_id, current_user)
    await _check_name_is_free(data.name, current_user, exclude_id=query["_id"])
    await workspace_collection.update_one(
        query, {"$set": {"name": data.name, "description": data.description}}
    )
    return await get_workspace(workspace_id, current_user)


async def delete_workspace(workspace_id, current_user):
    workspace = await get_owned_workspace(workspace_id, current_user)
    await workspace_collection.delete_one({"_id": workspace["_id"]})
    await topic_collection.delete_many({"workspace_id": workspace_id})
    for item in workspace.get("papers", []) + workspace.get("documents", []):
        files.remove(item)
    return {"message": "Workspace deleted successfully", "deleted": True}
