import pytest

from conftest import stored
from utils import files


def upload(api, user, workspace, name, content=b"hello"):
    return api.post("/documents/upload", files={"file": (name, content)},
                    data={"workspace_id": workspace}, headers=user)


def test_other_users_cannot_reach_a_workspace(api, login, workspace, paper):
    other = login("other@example.com")
    params = {"workspace_id": workspace}
    paper_id = paper["file_id"]
    requests = [
        ("GET", f"/workspaces/{workspace}", {}),
        ("DELETE", f"/workspaces/{workspace}", {}),
        ("GET", f"/papers/view/{paper_id}", params),
        ("DELETE", f"/papers/{paper_id}", params),
        ("GET", "/papers/search", {**params, "query": "spiral"}),
        ("GET", f"/reading/progress/{paper_id}", params),
        ("GET", "/topics/all", params),
        ("GET", f"/documents/{workspace}", {}),
    ]
    for method, url, query in requests:
        assert api.request(method, url, params=query, headers=other).status_code == 404, url
    assert api.get("/workspaces/", headers=other).json() == []


@pytest.mark.parametrize("bad_id", ["abc", "0" * 24])
def test_unknown_workspace_is_404(api, user, bad_id):
    assert api.get(f"/workspaces/{bad_id}", headers=user).status_code == 404
    assert api.get(f"/papers/dashboard/{bad_id}", headers=user).status_code == 404


def test_rename_and_duplicate_names(api, user, workspace):
    body = {"name": "Galaxies", "description": "x"}
    assert api.post("/workspaces/", json=body, headers=user).status_code == 400
    renamed = api.put(f"/workspaces/{workspace}", json={**body, "name": "Stars"}, headers=user)
    assert renamed.json()["name"] == "Stars"


def test_documents_open_with_their_content(api, user, workspace):
    document = upload(api, user, workspace, "../../notes.txt", b"hello").json()["document"]
    response = api.get(f"/documents/view/{document['file_id']}",
                       params={"workspace_id": workspace}, headers=user)
    assert response.content == b"hello"
    assert response.headers["content-type"].startswith("text/plain")


def test_html_is_sent_as_a_download_type(api, user, workspace):
    document = upload(api, user, workspace, "page.html", b"<script>1</script>").json()["document"]
    response = api.get(f"/documents/view/{document['file_id']}",
                       params={"workspace_id": workspace}, headers=user)
    assert response.headers["content-type"] == "application/octet-stream"


def test_upload_limits(api, user, workspace, monkeypatch):
    monkeypatch.setattr(files, "MAX_UPLOAD_MB", 1)
    assert upload(api, user, workspace, "big.txt", b"x" * (1024 * 1024 + 1)).status_code == 413
    assert upload(api, user, workspace, "empty.txt", b"").status_code == 400


def test_deleting_a_workspace_removes_its_files(api, user, workspace, paper):
    ids = [paper["file_id"], upload(api, user, workspace, "notes.txt").json()["document"]["file_id"]]
    assert stored(ids) == (2, 1)
    api.delete(f"/workspaces/{workspace}", headers=user)
    assert stored(ids) == (0, 0)
    assert api.get("/workspaces/", headers=user).json() == []
