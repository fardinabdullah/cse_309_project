import asyncio
import io
import os
import sys
from pathlib import Path

import motor.motor_asyncio
import mongomock_motor
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ["SECRET_KEY"] = "test-only-key-that-is-long-enough-for-hs256"


def fake_client(*args, **kwargs):
    return mongomock_motor.AsyncMongoMockClient()


# Use an in-memory database, whatever MONGO_URL says
motor.motor_asyncio.AsyncIOMotorClient = fake_client

from fastapi.testclient import TestClient  # noqa: E402
from reportlab.pdfgen.canvas import Canvas  # noqa: E402

import main  # noqa: E402
from database.mongodb import file_collection, text_collection  # noqa: E402

PASSWORD = "correct-horse"


def make_pdf(*pages):
    buffer = io.BytesIO()
    canvas = Canvas(buffer)
    for lines in pages:
        for i, line in enumerate(lines):
            canvas.drawString(72, 720 - 20 * i, line)
        canvas.showPage()
    canvas.save()
    return buffer.getvalue()


PAPER = make_pdf(
    ["How spiral galaxies change their shape", "Jane Smith", "2019", "1. Introduction", "Spiral arms are common."],
    ["2. Methods", "We counted arms."],
    ["3. Results", "Most galaxies had two arms."],
    ["4. Conclusion", "Spiral arms persist."],
)


def stored(file_ids):
    """How many of these files are in the database, and how many have saved text."""
    query = {"_id": {"$in": list(file_ids)}}
    return (asyncio.run(file_collection.count_documents(query)),
            asyncio.run(text_collection.count_documents(query)))


@pytest.fixture
def api():
    return TestClient(main.app)


@pytest.fixture
def login(api):
    def _login(email):
        api.post("/auth/signup", json={"name": "Test", "email": email, "password": PASSWORD})
        response = api.post("/auth/login", json={"email": email, "password": PASSWORD})
        return {"Authorization": f"Bearer {response.json()['access_token']}"}

    return _login


@pytest.fixture
def user(login, request):
    return login(f"{abs(hash(request.node.name))}@example.com")


@pytest.fixture
def workspace(api, user):
    body = {"name": "Galaxies", "description": "Reading list"}
    return api.post("/workspaces/", json=body, headers=user).json()["_id"]


@pytest.fixture
def paper(api, user, workspace):
    response = api.post("/papers/upload", files={"file": ("galaxies.pdf", PAPER)},
                        data={"workspace_id": workspace}, headers=user)
    assert response.status_code == 200, response.text
    return response.json()["paper"]
