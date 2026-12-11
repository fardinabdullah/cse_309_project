from typing import Literal

from pydantic import BaseModel, Field

Status = Literal["to_read", "reading", "done"]


class PaperUpdate(BaseModel):
    """Fields the reader can correct. Fields left out stay as they are."""

    title: str | None = Field(None, min_length=1, max_length=300)
    authors: str | None = Field(None, max_length=500)
    year: str | None = Field(None, max_length=10)
    journal: str | None = Field(None, max_length=300)
    status: Status | None = None
    tags: list[str] | None = Field(None, max_length=20)
    favorite: bool | None = None


class NoteCreate(BaseModel):
    text: str = Field(min_length=1, max_length=5000)
    page: int | None = Field(None, ge=1)
