from datetime import datetime, timedelta, timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field

from database.mongodb import feedback_collection
from utils.auth_dependency import get_current_user

router = APIRouter(prefix="/feedback", tags=["Feedback"])

# Enough for real use, low enough that one account can't flood the database
DAILY_LIMIT = 10


class Feedback(BaseModel):
    kind: Literal["idea", "problem", "praise", "other"] = "idea"
    message: str = Field(min_length=3, max_length=2000)
    page: str | None = Field(default=None, max_length=100)


@router.post("")
async def send_feedback(data: Feedback, current_user=Depends(get_current_user)):
    since = (datetime.now(timezone.utc) - timedelta(days=1)).isoformat()
    sent = await feedback_collection.count_documents(
        {"user_id": current_user["user_id"], "created_at": {"$gte": since}}
    )
    if sent >= DAILY_LIMIT:
        raise HTTPException(status_code=429, detail="Thanks! You've sent a lot of feedback today. Please try again tomorrow.")

    await feedback_collection.insert_one({
        "user_id": current_user["user_id"],
        "email": current_user.get("email"),
        "kind": data.kind,
        "message": data.message.strip(),
        "page": data.page,
        "created_at": datetime.now(timezone.utc).isoformat(),
    })
    return {"message": "Thanks for the feedback!"}
