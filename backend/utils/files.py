import os
import uuid
from pathlib import Path

from bson import Binary
from fastapi import HTTPException, UploadFile

from database.mongodb import file_collection, text_collection

# A MongoDB document can hold up to 16 MB, so files must stay a little under that
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "15"))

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


async def store(content: bytes, filename: str, owner_id: str, page_texts=None) -> dict:
    """Save a file under a generated id. The user's filename never becomes a path."""
    file_id = str(uuid.uuid4())
    await file_collection.insert_one(
        {"_id": file_id, "owner_id": owner_id, "size": len(content), "data": Binary(content)}
    )
    if page_texts is not None:
        await text_collection.insert_one({"_id": file_id, "pages": page_texts})
    return {"file_id": file_id, "filename": filename, "has_file": True}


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


def media_type(filename: str) -> str:
    return SAFE_MEDIA_TYPES.get(Path(filename or "").suffix.lower(), "application/octet-stream")
