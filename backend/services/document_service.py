from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from utils import files

FILE_TYPES = {
    "pdf": ["pdf"],
    "word": ["doc", "docx"],
    "excel": ["xls", "xlsx", "csv"],
    "powerpoint": ["ppt", "pptx"],
    "image": ["jpg", "jpeg", "png", "gif", "bmp", "webp"],
    "text": ["txt", "md", "json"],
    "archive": ["zip", "rar", "7z"],
}


def get_file_type(filename: str) -> str:
    extension = Path(filename).suffix.lower().lstrip(".")
    for file_type, extensions in FILE_TYPES.items():
        if extension in extensions:
            return file_type
    return "other"


async def build_document(content: bytes, filename: str, user_id: str, name=None, description="") -> dict:
    """Store the file and return its database record."""
    stored = await files.store(content, filename, user_id)
    now = datetime.now(timezone.utc).isoformat()
    return {
        **stored,
        "name": name or filename,
        "description": description,
        "file_type": get_file_type(filename),
        "file_size": len(content),
        "current_version": 1,
        "versions": [{"version": 1, "file_size": len(content), "uploaded_at": now}],
        "uploaded_at": now,
        "uploaded_by": user_id,
    }


def get_document_stats(documents: list) -> dict:
    total_size = sum(doc.get("file_size", 0) for doc in documents)
    return {
        "total_documents": len(documents),
        "by_type": dict(Counter(doc.get("file_type", "other") for doc in documents)),
        "total_size_mb": round(total_size / (1024 * 1024), 2),
    }


def get_recent_versions(documents: list, limit: int = 5) -> list:
    versions = [
        {"document_name": doc.get("name", "Untitled"), "version": version}
        for doc in documents
        for version in doc.get("versions", [])
    ]
    versions.sort(key=lambda item: item["version"].get("uploaded_at", ""), reverse=True)
    return versions[:limit]
