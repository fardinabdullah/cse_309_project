import httpx
import pytest

from conftest import PASSWORD, PAPER, make_pdf, stored
from services import paper_service
from utils import files, login_limit


def signup(api, email, password=PASSWORD):
    return api.post("/auth/signup", json={"name": "Ada", "email": email, "password": password})


def login(api, email, password=PASSWORD):
    return api.post("/auth/login", json={"email": email, "password": password})


def test_email_capitals_do_not_matter(api):
    assert signup(api, "Mixed.Case@Example.com").status_code == 200
    assert signup(api, "mixed.case@example.com").status_code == 400
    assert login(api, "MIXED.CASE@example.com").status_code == 200


def test_repeated_wrong_passwords_are_blocked(api, monkeypatch):
    monkeypatch.setattr(login_limit, "MAX_FAILURES", 3)
    signup(api, "guess@example.com")
    for _ in range(3):
        assert login(api, "guess@example.com", "wrong-password").status_code == 401
    # Locked now, even with the right password
    assert login(api, "guess@example.com").status_code == 429
    login_limit.reset("guess@example.com")
    assert login(api, "guess@example.com").status_code == 200


def test_account_details_include_storage(api, user, paper):
    me = api.get("/auth/me", headers=user).json()
    assert me["name"] == "Test" and me["storage"]["used_bytes"] > 0
    assert me["storage"]["quota_mb"] == files.USER_QUOTA_MB


def test_password_can_be_changed(api, login):
    headers = login("changer@example.com")
    wrong = {"current_password": "not-it", "new_password": "brand-new-pass"}
    assert api.post("/auth/change-password", json=wrong, headers=headers).status_code == 403
    right = {"current_password": PASSWORD, "new_password": "brand-new-pass"}
    assert api.post("/auth/change-password", json=right, headers=headers).status_code == 200
    assert login_attempt(api, "changer@example.com", PASSWORD) == 401
    assert login_attempt(api, "changer@example.com", "brand-new-pass") == 200


def login_attempt(api, email, password):
    return api.post("/auth/login", json={"email": email, "password": password}).status_code


def test_deleting_an_account_removes_everything(api, login):
    headers = login("leaver@example.com")
    workspace = api.post("/workspaces/", json={"name": "W", "description": ""}, headers=headers).json()["_id"]
    paper = api.post("/papers/upload", files={"file": ("p.pdf", PAPER)},
                     data={"workspace_id": workspace}, headers=headers).json()["paper"]

    assert api.post("/auth/delete-account", json={"password": "wrong"}, headers=headers).status_code == 403
    assert api.post("/auth/delete-account", json={"password": PASSWORD}, headers=headers).status_code == 200
    assert stored([paper["file_id"]]) == (0, 0)
    assert login_attempt(api, "leaver@example.com", PASSWORD) == 401
    assert api.get("/auth/me", headers=headers).status_code == 401


def test_the_same_pdf_is_not_added_twice(api, user, workspace, paper):
    again = api.post("/papers/upload", files={"file": ("copy.pdf", PAPER)},
                     data={"workspace_id": workspace}, headers=user)
    assert again.status_code == 409

    other = make_pdf(["Another paper"])
    bulk = api.post("/papers/upload/bulk", data={"workspace_id": workspace}, headers=user,
                    files=[("files", ("copy.pdf", PAPER)), ("files", ("new.pdf", other)),
                           ("files", ("new-again.pdf", other))])
    body = bulk.json()
    assert [p["filename"] for p in body["papers"]] == ["new.pdf"]
    assert body["skipped"] == ["copy.pdf", "new-again.pdf"]


def test_storage_quota(api, user, workspace, monkeypatch):
    monkeypatch.setattr(files, "USER_QUOTA_MB", 0)
    response = api.post("/papers/upload", files={"file": ("p.pdf", make_pdf(["Quota"]))},
                        data={"workspace_id": workspace}, headers=user)
    assert response.status_code == 413
    assert "Not enough space" in response.json()["detail"]


def test_too_many_files_at_once(api, user, workspace, monkeypatch):
    monkeypatch.setattr(files, "MAX_FILES_PER_UPLOAD", 2)
    uploads = [("files", (f"{i}.txt", f"file {i}".encode())) for i in range(3)]
    response = api.post("/documents/upload/bulk", data={"workspace_id": workspace},
                        headers=user, files=uploads)
    assert response.status_code == 400


SEARCH_FEED = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><id>http://arxiv.org/abs/2311.12098v2</id><title>Union Through UNITY</title>
<published>2023-11-20T00:00:00Z</published><summary>Supernovae.</summary>
<author><name>David Rubin</name></author><arxiv:primary_category term="astro-ph.CO"/></entry>
<entry><id>http://arxiv.org/abs/astro-ph/9805201v1</id><title>Observational Evidence</title>
<published>1998-05-15T00:00:00Z</published><summary>Acceleration.</summary>
<author><name>Adam Riess</name></author></entry></feed>"""


def test_arxiv_search_marks_papers_already_added(api, user, workspace, monkeypatch):
    asked = []

    def handler(request):
        asked.append(request.url.params.get("search_query"))
        if request.url.path.startswith("/pdf"):
            return httpx.Response(200, content=PAPER)
        if "id_list" in request.url.params:
            return httpx.Response(200, text=SEARCH_FEED.split("<entry>")[0] + "<entry>"
                                  + SEARCH_FEED.split("<entry>")[1].split("</feed>")[0] + "</feed>")
        return httpx.Response(200, text=SEARCH_FEED)

    real = httpx.AsyncClient
    monkeypatch.setattr(paper_service.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    api.post("/papers/import/arxiv", data={"arxiv_id": "2311.12098", "workspace_id": workspace},
             headers=user)
    found = api.get("/papers/arxiv/search", headers=user,
                    params={"query": "dark energy!", "workspace_id": workspace}).json()["results"]
    assert "all:dark AND all:energy" in asked
    assert [(r["arxiv_id"], r["already_added"]) for r in found] == [
        ("2311.12098", True), ("astro-ph/9805201", False)]
    assert found[1]["journal"] == "arXiv:astro-ph/9805201"


@pytest.mark.parametrize("query", ["!!", ""])
def test_arxiv_search_needs_words(api, user, workspace, query):
    response = api.get("/papers/arxiv/search", headers=user,
                       params={"query": query, "workspace_id": workspace})
    assert response.status_code in (400, 422)
