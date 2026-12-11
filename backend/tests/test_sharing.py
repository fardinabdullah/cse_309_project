import asyncio

import routes.sharing as sharing
from database.mongodb import workspace_collection
from tests.conftest import PAPER


def test_share_link_shows_a_read_only_copy(api, user, workspace, paper):
    file_id = paper["file_id"]
    api.post(f"/papers/{file_id}/notes", params={"workspace_id": workspace},
             json={"text": "Key figure on page 2", "page": 2}, headers=user)
    token = api.post(f"/workspaces/{workspace}/share", headers=user).json()["share_token"]

    shared = api.get(f"/shared/{token}")
    assert shared.status_code == 200
    body = shared.json()
    assert body["name"] == "Galaxies" and body["owner"] == "Test" and not body["demo"]
    shown = body["papers"][0]
    assert shown["notes"] == [{"text": "Key figure on page 2", "page": 2}]
    assert "sha256" not in shown and "uploaded_by" not in shown

    pdf = api.get(f"/shared/{token}/papers/{file_id}")
    assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF")


def test_sharing_again_keeps_the_same_link(api, user, workspace):
    first = api.post(f"/workspaces/{workspace}/share", headers=user).json()["share_token"]
    again = api.post(f"/workspaces/{workspace}/share", headers=user).json()["share_token"]
    assert first == again and len(first) >= 20


def test_turning_sharing_off_breaks_the_link(api, user, workspace):
    token = api.post(f"/workspaces/{workspace}/share", headers=user).json()["share_token"]
    assert api.delete(f"/workspaces/{workspace}/share", headers=user).status_code == 200
    assert api.get(f"/shared/{token}").status_code == 404


def test_only_the_owner_can_share(api, user, workspace, login):
    stranger = login("stranger-share@example.com")
    assert api.post(f"/workspaces/{workspace}/share", headers=stranger).status_code == 404
    assert api.post(f"/workspaces/{workspace}/share").status_code == 401


def test_bad_links_are_404(api):
    assert api.get("/shared/not-a-real-link-123").status_code == 404
    assert api.get("/shared/%24where").status_code == 404


def test_demo_is_built_once_from_arxiv(api, monkeypatch):
    asked = []

    async def fake_fetch(arxiv_id):
        asked.append(arxiv_id)
        return {"title": f"Paper {arxiv_id}", "authors": "A. Author", "year": "1998",
                "arxiv_id": arxiv_id}, PAPER

    monkeypatch.setattr(sharing, "fetch_arxiv", fake_fetch)
    first = api.get("/shared/demo")
    assert first.status_code == 200
    body = first.json()
    assert body["demo"] and body["owner"] is None
    assert [p["status"] for p in body["papers"]] == ["done", "reading", "to_read"]
    assert body["papers"][0]["current_page"] == body["papers"][0]["pages"]
    assert all(p["notes"] for p in body["papers"])

    api.get("/shared/demo")
    assert len(asked) == 3
    pdf = api.get(f"/shared/demo/papers/{body['papers'][1]['file_id']}")
    assert pdf.status_code == 200
    asyncio.run(workspace_collection.delete_many({"owner_id": "demo"}))
