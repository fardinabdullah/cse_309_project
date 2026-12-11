from database.mongodb import feedback_collection
import asyncio

run = asyncio.run


def test_feedback_is_saved(api, user):
    response = api.post("/feedback", json={"kind": "problem", "message": "Search is slow", "page": "papers"},
                        headers=user)
    assert response.status_code == 200
    saved = run(feedback_collection.find_one({"message": "Search is slow"}))
    assert saved["kind"] == "problem" and saved["page"] == "papers"


def test_feedback_needs_sign_in_and_text(api, user):
    assert api.post("/feedback", json={"message": "hello"}).status_code == 401
    assert api.post("/feedback", json={"message": ""}, headers=user).status_code == 422
    assert api.post("/feedback", json={"kind": "spam", "message": "hello"}, headers=user).status_code == 422


def test_feedback_has_a_daily_limit(api, login):
    headers = login("chatty@example.com")
    for _ in range(10):
        assert api.post("/feedback", json={"message": "one more idea"}, headers=headers).status_code == 200
    assert api.post("/feedback", json={"message": "one more idea"}, headers=headers).status_code == 429


def test_deleting_the_account_deletes_its_feedback(api, login):
    headers = login("leaving@example.com")
    api.post("/feedback", json={"message": "bye for now"}, headers=headers)
    response = api.post("/auth/delete-account", json={"password": "correct-horse"}, headers=headers)
    assert response.status_code == 200
    assert run(feedback_collection.count_documents({"message": "bye for now"})) == 0
