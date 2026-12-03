import os
import uuid
from pathlib import Path

from fastapi import HTTPException, UploadFile

UPLOAD_DIR = Path(os.getenv("UPLOAD_DIR", "uploads"))
MAX_UPLOAD_MB = int(os.getenv("MAX_UPLOAD_MB", "20"))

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


async def read_upload(file: UploadFile) -> bytes:
    content = await file.read(MAX_UPLOAD_MB * 1024 * 1024 + 1)
    if len(content) > MAX_UPLOAD_MB * 1024 * 1024:
        raise HTTPException(status_code=413, detail=f"Files can be up to {MAX_UPLOAD_MB} MB")
    if not content:
        raise HTTPException(status_code=400, detail="The file is empty")
    return content


def store(content: bytes, filename: str) -> dict:
    """Save a file under a generated name. The user's filename never becomes a path."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    file_id = str(uuid.uuid4())
    path = UPLOAD_DIR / file_id
    path.write_bytes(content)
    return {"file_id": file_id, "filename": filename, "file_path": str(path)}


def media_type(filename: str) -> str:
    return SAFE_MEDIA_TYPES.get(Path(filename).suffix.lower(), "application/octet-stream")


def remove(item: dict) -> None:
    if item.get("file_path"):
        Path(item["file_path"]).unlink(missing_ok=True)


def existing_path(item: dict) -> str:
    path = item.get("file_path")
    if not path or not os.path.exists(path):
        raise HTTPException(status_code=404, detail="The file is not available")
    return path
