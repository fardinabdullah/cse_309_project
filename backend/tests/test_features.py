import httpx
import pytest

from conftest import PAPER
from services import paper_service


def edit(api, user, workspace, paper, **changes):
    return api.patch(f"/papers/{paper['file_id']}", params={"workspace_id": workspace},
                     json=changes, headers=user)


def saved_paper(api, user, workspace):
    return api.get(f"/workspaces/{workspace}", headers=user).json()["papers"][0]


def test_new_papers_start_unread(paper):
    assert (paper["status"], paper["tags"], paper["notes"]) == ("to_read", [], [])


def test_details_can_be_corrected(api, user, workspace, paper):
    response = edit(api, user, workspace, paper, title="Spiral galaxies", year="2020",
                    tags=["Galaxies", " galaxies ", "", "Review"], favorite=True)
    assert response.status_code == 200
    saved = saved_paper(api, user, workspace)
    assert (saved["title"], saved["year"], saved["authors"]) == ("Spiral galaxies", "2020", "Jane Smith")
    assert saved["tags"] == ["Galaxies", "Review"] and saved["favorite"] is True


def test_a_rename_reaches_the_topics(api, user, workspace, paper):
    api.post("/topics/add", headers=user, params={
        "workspace_id": workspace, "topic": "Dust", "category": "easy", "paper_id": paper["file_id"]})
    edit(api, user, workspace, paper, title="Dusty spirals")
    topics = api.get("/topics/all", params={"workspace_id": workspace}, headers=user).json()
    assert topics["easy"]["Dust"]["papers"][0]["title"] == "Dusty spirals"


@pytest.mark.parametrize("changes", [{"status": "finished"}, {"title": ""}, {"tags": ["x"] * 21}])
def test_bad_edits_are_rejected(api, user, workspace, paper, changes):
    assert edit(api, user, workspace, paper, **changes).status_code == 422


def test_reading_updates_the_status(api, user, workspace, paper):
    def read(page):
        api.post("/reading/progress", headers=user, params={
            "paper_id": paper["file_id"], "workspace_id": workspace, "page": page})
        return saved_paper(api, user, workspace)["status"]

    assert read(2) == "reading"
    assert read(4) == "done"
    assert read(1) == "done"


def test_notes_are_added_and_deleted(api, user, workspace, paper):
    url, where = f"/papers/{paper['file_id']}/notes", {"workspace_id": workspace}
    first = api.post(url, params=where, json={"text": "Check eq. 3", "page": 2}, headers=user).json()
    api.post(url, params=where, json={"text": "Good intro"}, headers=user)
    notes = saved_paper(api, user, workspace)["notes"]
    assert [(n["text"], n["page"]) for n in notes] == [("Check eq. 3", 2), ("Good intro", None)]

    assert api.delete(f"{url}/{first['note']['id']}", params=where, headers=user).status_code == 200
    assert api.delete(f"{url}/{first['note']['id']}", params=where, headers=user).status_code == 404
    assert [n["text"] for n in saved_paper(api, user, workspace)["notes"]] == ["Good intro"]
    assert api.post(url, params=where, json={"text": ""}, headers=user).status_code == 422


def test_other_users_cannot_edit_or_annotate(api, login, workspace, paper):
    other = login("intruder@example.com")
    where = {"workspace_id": workspace}
    assert api.patch(f"/papers/{paper['file_id']}", params=where, json={"title": "x"},
                     headers=other).status_code == 404
    assert api.post(f"/papers/{paper['file_id']}/notes", params=where, json={"text": "x"},
                    headers=other).status_code == 404


@pytest.mark.parametrize("text, expected", [
    ("2311.12098", "2311.12098"),
    ("arXiv:2311.12098v2", "2311.12098v2"),
    ("https://arxiv.org/abs/2311.12098", "2311.12098"),
    ("https://arxiv.org/pdf/astro-ph/0601001v1", "astro-ph/0601001v1"),
])
def test_arxiv_ids_are_recognised(text, expected):
    assert paper_service.parse_arxiv_id(text) == expected


FEED = """<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom">
<entry><title>Union Through
  UNITY</title><published>2023-11-20T00:00:00Z</published><summary>Supernovae.</summary>
<author><name>David Rubin</name></author><author><name>Greg Aldering</name></author>
<arxiv:primary_category term="astro-ph.CO"/></entry></feed>"""


def fake_arxiv(monkeypatch, pdf=PAPER, feed=FEED):
    asked = []

    def handler(request):
        asked.append(request.url.path)
        if request.url.host == "export.arxiv.org":
            return httpx.Response(200, text=feed)
        return httpx.Response(200, content=pdf)

    real = httpx.AsyncClient
    monkeypatch.setattr(paper_service.httpx, "AsyncClient",
                        lambda **kw: real(transport=httpx.MockTransport(handler), **kw))
    return asked


def test_arxiv_import_saves_details_and_pdf(api, user, workspace, monkeypatch):
    asked = fake_arxiv(monkeypatch)
    data = {"arxiv_id": "arXiv:2311.12098", "workspace_id": workspace}
    response = api.post("/papers/import/arxiv", data=data, headers=user)
    assert response.status_code == 200, response.text
    paper = response.json()["paper"]
    assert asked == ["/api/query", "/pdf/2311.12098"]
    assert (paper["title"], paper["authors"], paper["year"]) == (
        "Union Through UNITY", "David Rubin, Greg Aldering", "2023")
    assert paper["journal"] == "arXiv:2311.12098 [astro-ph.CO]" and paper["pages"] == 4

    opened = api.get(f"/papers/view/{paper['file_id']}", params={"workspace_id": workspace}, headers=user)
    assert opened.content == PAPER
    found = api.get("/papers/search", params={"query": "spiral", "workspace_id": workspace}, headers=user)
    assert found.json()["total_results"] == 1

    again = api.post("/papers/import/arxiv", data=data, headers=user)
    assert again.status_code == 409


def test_unknown_arxiv_id_is_404(api, user, workspace, monkeypatch):
    fake_arxiv(monkeypatch, feed='<feed xmlns="http://www.w3.org/2005/Atom"></feed>')
    response = api.post("/papers/import/arxiv", headers=user,
                        data={"arxiv_id": "2311.99999", "workspace_id": workspace})
    assert response.status_code == 404


def test_dashboard_counts_statuses(api, user, workspace, paper):
    edit(api, user, workspace, paper, status="done")
    stats = api.get(f"/papers/dashboard/{workspace}", headers=user).json()
    assert stats["by_status"] == {"done": 1}


def test_contents_lines_are_not_taken_as_sections():
    from services.paper_service import extract_sections
    pages = ["Contents\nIntroduction 3\nReferences 45", "1. Introduction\nText", "References\n[1] A."]
    assert extract_sections(pages) == [
        {"name": "Introduction", "start_page": 2},
        {"name": "References", "start_page": 3},
    ]
