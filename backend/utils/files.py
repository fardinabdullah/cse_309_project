import hashlib
import os
import uuid
from pathlib import Path

from bson import Binary
from fastapi import HTTPException, UploadFile

from database.mongodb import file_collection, text_collection

# A MongoDB document can hold up to 16 MB, so files must stay a little under that
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))
# Anyone can sign up, so each account gets a share of the free 512 MB database
USER_QUOTA_MB = int(os.getenv("USER_QUOTA_MB", "100"))
MAX_FILES_PER_UPLOAD = int(os.getenv("MAX_FILES_PER_UPLOAD", "10"))
MB = 1024 * 1024

# Types the browser may display. Everything else is sent as a download, so an
# uploaded HTML or SVG file can't run scripts inside the app.
SAFE_MEDIA_TYPES = {
    ".pdf": "application/pdf",
    ".png": "image/png",
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".gif": "image/gif",
    ".webp": "image/webp",
    ".bmp": "image/bmp",
    ".txt": "text/plain",
    ".md": "text/plain",
    ".csv": "text/plain",
    ".json": "text/plain",
}


def check_size(content: bytes) -> bytes:
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Files can be up to {MAX_UPLOAD_MB} MB")
    if not content:
        raise HTTPException(status_code=400, detail="The file is empty")
    return content


async def read_upload(file: UploadFile) -> bytes:
    return check_size(await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1))


def check_count(uploads: list) -> None:
    if len(uploads) > MAX_FILES_PER_UPLOAD:
        raise HTTPException(status_code=400,
                            detail=f"Upload up to {MAX_FILES_PER_UPLOAD} files at a time")


def fingerprint(content: bytes) -> str:
    return hashlib.sha256(content).hexdigest()


async def used_bytes(owner_id: str) -> int:
    return sum([doc.get("size", 0) async for doc in file_collection.find({"owner_id": owner_id}, {"size": 1})])


async def usage(owner_id: str) -> dict:
    used = await used_bytes(owner_id)
    return {"used_bytes": used, "used_mb": round(used / MB, 2), "quota_mb": USER_QUOTA_MB}


async def check_quota(owner_id: str, new_bytes: int) -> None:
    used = await used_bytes(owner_id)
    if used + new_bytes > USER_QUOTA_MB * MB:
        raise HTTPException(
            status_code=413,
            detail=f"Not enough space: you have used {used / MB:.1f} of your {USER_QUOTA_MB} MB. "
                   "Delete some files to make room.",
        )


async def accept_new(uploads: list[tuple[bytes, str]], existing: list[dict], owner_id: str):
    """Leave out files the workspace already has, then check there is room for the rest.

    Returns the new (content, filename) pairs and the names of the files left out.
    """
    seen = {item.get("sha256") for item in existing if item.get("sha256")}
    fresh, skipped = [], []
    for content, filename in uploads:
        digest = fingerprint(content)
        if digest in seen:
            skipped.append(filename)
        else:
            seen.add(digest)
            fresh.append((content, filename))
    await check_quota(owner_id, sum(len(content) for content, _ in fresh))
    return fresh, skipped


def already_added(filename: str) -> HTTPException:
    return HTTPException(status_code=409, detail=f"{filename} is already in this workspace")


async def store(content: bytes, filename: str, owner_id: str, page_texts=None) -> dict:
    """Save a file under a generated id. The user's filename never becomes a path."""
    file_id = str(uuid.uuid4())
    await file_collection.insert_one(
        {"_id": file_id, "owner_id": owner_id, "size": len(content), "data": Binary(content)}
    )
    if page_texts is not None:
        await text_collection.insert_one({"_id": file_id, "pages": page_texts})
    return {"file_id": file_id, "filename": filename, "has_file": True, "sha256": fingerprint(content)}


async def load(item: dict) -> bytes:
    stored = await file_collection.find_one({"_id": item.get("file_id")}) if item.get("has_file") else None
    if not stored:
        raise HTTPException(status_code=404, detail="The file is not available")
    return bytes(stored["data"])


async def page_texts(items: list[dict]) -> dict[str, list[str]]:
    """The saved page text of each item, by file id."""
    ids = [item["file_id"] for item in items if item.get("has_file")]
    return {doc["_id"]: doc["pages"] async for doc in text_collection.find({"_id": {"$in": ids}})}


async def remove(items: list[dict]) -> None:
    ids = [item["file_id"] for item in items if item.get("file_id")]
    if ids:
        await file_collection.delete_many({"_id": {"$in": ids}})
        await text_collection.delete_many({"_id": {"$in": ids}})


async def remove_owner(owner_id: str) -> None:
    """Remove every file an account stored, including any left behind."""
    ids = [doc["_id"] async for doc in file_collection.find({"owner_id": owner_id}, {"_id": 1})]
    await remove([{"file_id": file_id} for file_id in ids])


def media_type(filename: str) -> str:
    return SAFE_MEDIA_TYPES.get(Path(filename or "").suffix.lower(), "application/octet-stream")
