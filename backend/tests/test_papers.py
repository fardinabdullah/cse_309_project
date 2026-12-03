import httpx
import pytest

from conftest import PAPER
from services import paper_service


def test_metadata_and_section_pages_are_extracted(paper):
    assert paper["title"] == "How spiral galaxies change their shape"
    assert paper["authors"] == "Jane Smith"
    assert paper["year"] == "2019"
    assert paper["pages"] == 4
    assert [(s["name"], s["start_page"]) for s in paper["sections"]] == [
        ("Introduction", 1), ("Methods", 2), ("Results", 3), ("Conclusion", 4)]


def test_reading_progress_is_saved(api, user, workspace, paper):
    where = {"paper_id": paper["file_id"], "workspace_id": workspace}
    assert api.post("/reading/progress", params={**where, "page": 3}, headers=user).status_code == 200

    saved = api.get(f"/reading/progress/{paper['file_id']}",
                    params={"workspace_id": workspace}, headers=user).json()
    assert saved["progress"]["current_page"] == 3
    assert saved["progress"]["progress_percentage"] == 75
    assert [s["is_completed"] for s in saved["sections"]] == [True, True, False, False]


def test_progress_past_the_last_page_is_rejected(api, user, workspace, paper):
    params = {"paper_id": paper["file_id"], "workspace_id": workspace, "page": 5}
    assert api.post("/reading/progress", params=params, headers=user).status_code == 400


def test_search_result_opens_the_paper(api, user, workspace, paper):
    found = api.get("/papers/search", params={"query": "spiral ARMS", "workspace_id": workspace},
                    headers=user).json()["results"]
    assert [m["page"] for m in found[0]["matches"]] == [1, 4]

    opened = api.get(f"/papers/view/{found[0]['paper_id']}",
                     params={"workspace_id": workspace}, headers=user)
    assert opened.content == PAPER


def test_a_file_that_is_not_a_pdf_is_rejected(api, user, workspace):
    response = api.post("/papers/upload", files={"file": ("fake.pdf", b"hello")},
                        data={"workspace_id": workspace}, headers=user)
    assert response.status_code == 400


def test_bulk_upload_and_delete(api, user, workspace, tmp_path):
    response = api.post("/papers/upload/bulk", data={"workspace_id": workspace}, headers=user,
                        files=[("files", ("a.pdf", PAPER)), ("files", ("b.pdf", PAPER))])
    papers = response.json()["papers"]
    assert len(papers) == 2 and len(list(tmp_path.iterdir())) == 2

    api.delete(f"/papers/{papers[0]['file_id']}", params={"workspace_id": workspace}, headers=user)
    left = api.get(f"/workspaces/{workspace}", headers=user).json()["papers"]
    assert [p["filename"] for p in left] == ["b.pdf"]
    assert len(list(tmp_path.iterdir())) == 1


def test_topics_are_stored_and_grouped(api, user, workspace, paper):
    where = {"workspace_id": workspace, "topic": "MCMC"}
    add = {**where, "category": "hard", "paper_id": paper["file_id"]}
    for _ in range(2):  # rating twice must not duplicate the paper
        assert api.post("/topics/add", params=add, headers=user).status_code == 200
    topics = api.get("/topics/all", params={"workspace_id": workspace}, headers=user).json()
    assert [p["id"] for p in topics["hard"]["MCMC"]["papers"]] == [paper["file_id"]]

    api.post("/topics/move", params={**where, "to_category": "easy"}, headers=user)
    topics = api.get("/topics/all", params={"workspace_id": workspace}, headers=user).json()
    assert topics["hard"] == {} and "MCMC" in topics["easy"]


@pytest.mark.parametrize("status, expected", [(200, 200), (404, 404), (500, 502)])
def test_doi_import(api, user, workspace, monkeypatch, status, expected):
    message = {"title": ["A paper"], "author": [{"family": "Curie"}], "issued": {"date-parts": [[1911]]}}
    asked = []

    def crossref(request):
        asked.append(str(request.url))
        return httpx.Response(status, json={"message": message})

    real = httpx.AsyncClient
    monkeypatch.setattr(paper_service.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(crossref), **kw))
    response = api.post("/papers/import/doi", headers=user,
                        data={"doi": "https://doi.org/10.1000/xyz", "workspace_id": workspace})
    assert response.status_code == expected
    assert asked == ["https://api.crossref.org/works/10.1000%2Fxyz"]
    if expected == 200:
        paper = response.json()["paper"]
        assert (paper["title"], paper["authors"], paper["year"]) == ("A paper", "Curie", "1911")
        assert paper["file_id"]
