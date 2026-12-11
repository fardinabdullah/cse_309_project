import logging
import os
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from database.mongodb import (
    client,
    file_collection,
    topic_collection,
    user_collection,
    workspace_collection,
)
from routes.auth import router as auth_router
from routes.documents import router as documents_router
from routes.feedback import router as feedback_router
from routes.paper import router as paper_router
from routes.reading import router as reading_router
from routes.sharing import router as sharing_router
from routes.topics import router as topics_router
from routes.workspace import router as workspace_router

logger = logging.getLogger(__name__)

DEFAULT_ORIGINS = "http://localhost:5173,http://127.0.0.1:5173,https://fardinabdullah.github.io"

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Indexes keep look-ups fast as data grows. A failure here shouldn't stop the
    # server: it can still answer, and /health reports the database problem.
    try:
        await user_collection.create_index("email")
        await workspace_collection.create_index("owner_id")
        await file_collection.create_index("owner_id")
        await topic_collection.create_index([("workspace_id", 1), ("topic", 1)])
        await workspace_collection.create_index("share_token", sparse=True)
    except Exception:
        logger.exception("Could not create database indexes")
    yield


app = FastAPI(title="Smart Workspace Manager API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.getenv("CORS_ORIGINS", DEFAULT_ORIGINS).split(","),
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(workspace_router)
app.include_router(auth_router, prefix="/auth", tags=["Authentication"])
app.include_router(paper_router)
app.include_router(reading_router)
app.include_router(topics_router)
app.include_router(documents_router)
app.include_router(feedback_router)
app.include_router(sharing_router)


@app.get("/")
def home():
    return {"message": "Smart Workspace Manager API"}


@app.get("/health")
async def health():
    try:
        await client.admin.command("ping")
    except Exception:
        logger.exception("Database check failed")
        raise HTTPException(status_code=503, detail="Database unavailable")
    return {"status": "ok"}
