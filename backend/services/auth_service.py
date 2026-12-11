import re
from datetime import datetime, timezone

from bson import ObjectId
from fastapi import HTTPException

from database.mongodb import (
    feedback_collection,
    topic_collection,
    user_collection,
    workspace_collection,
)
from models.user import UserCreate, UserLogin
from utils import files, login_limit
from utils.security import create_access_token, hash_password, verify_password


def same_email(email: str) -> dict:
    """Match an address whatever its capitals. Older accounts kept them as typed."""
    return {"email": {"$regex": f"^{re.escape(email)}$", "$options": "i"}}


async def create_user(data: UserCreate):
    if await user_collection.find_one(same_email(data.email)):
        return None

    user = {
        "name": data.name.strip(),
        "email": data.email.lower(),
        "password": hash_password(data.password),
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await user_collection.insert_one(user)
    user["user_id"] = str(result.inserted_id)
    return user


async def login_user(data: UserLogin):
    key = data.email.lower()
    login_limit.check(key)
    user = await user_collection.find_one(same_email(data.email))
    if not user or not verify_password(data.password, user["password"]):
        login_limit.record_failure(key)
        return None

    login_limit.reset(key)
    token = create_access_token({"sub": str(user["_id"]), "email": user["email"]})
    return {"access_token": token, "token_type": "bearer"}


async def get_account(current_user: dict) -> dict:
    user = await find_user(current_user)
    return {
        "user_id": str(user["_id"]),
        "name": user.get("name", ""),
        "email": user["email"],
        "created_at": user.get("created_at"),
        "storage": await files.usage(current_user["user_id"]),
    }


async def find_user(current_user: dict) -> dict:
    user_id = current_user["user_id"]
    user = await user_collection.find_one({"_id": ObjectId(user_id)}) if ObjectId.is_valid(user_id) else None
    if not user:
        raise HTTPException(status_code=401, detail="This account no longer exists")
    return user


async def check_password(user: dict, password: str) -> None:
    key = user["email"].lower()
    login_limit.check(key)
    if not verify_password(password, user["password"]):
        login_limit.record_failure(key)
        raise HTTPException(status_code=403, detail="That password is not correct")


async def change_password(current_user: dict, current: str, new: str) -> None:
    user = await find_user(current_user)
    await check_password(user, current)
    await user_collection.update_one({"_id": user["_id"]}, {"$set": {"password": hash_password(new)}})


async def delete_account(current_user: dict, password: str) -> None:
    """Delete the account with all its workspaces, files, topics and feedback."""
    user = await find_user(current_user)
    await check_password(user, password)
    owner = current_user["user_id"]
    workspace_ids = []
    async for workspace in workspace_collection.find({"owner_id": owner}):
        workspace_ids.append(str(workspace["_id"]))
        await files.remove(workspace.get("papers", []) + workspace.get("documents", []))
    await files.remove_owner(owner)
    await topic_collection.delete_many({"workspace_id": {"$in": workspace_ids}})
    await workspace_collection.delete_many({"owner_id": owner})
    await feedback_collection.delete_many({"user_id": owner})
    await user_collection.delete_one({"_id": user["_id"]})
