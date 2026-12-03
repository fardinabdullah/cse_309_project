from pydantic import BaseModel, Field


class Workspace(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    description: str = Field(max_length=1000)
