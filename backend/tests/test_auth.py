import os
import subprocess
import sys
from pathlib import Path

from jose import jwt

BACKEND = Path(__file__).resolve().parents[1]


def test_app_refuses_to_start_without_a_secret_key():
    env = {**os.environ, "SECRET_KEY": ""}
    result = subprocess.run([sys.executable, "-c", "import utils.security"],
                            cwd=BACKEND, env=env, capture_output=True, text=True)
    assert result.returncode != 0
    assert "SECRET_KEY is not set" in result.stderr


def test_token_signed_with_another_key_is_rejected(api, user):
    user_id = api.get("/auth/me", headers=user).json()["user_id"]
    forged = jwt.encode({"sub": user_id}, "a-key-an-attacker-might-guess", algorithm="HS256")
    response = api.get("/workspaces/", headers={"Authorization": f"Bearer {forged}"})
    assert response.status_code == 401


def test_wrong_password_and_duplicate_signup(api, login):
    login("dup@example.com")
    again = {"name": "Test", "email": "dup@example.com", "password": "another-password"}
    assert api.post("/auth/signup", json=again).status_code == 400
    wrong = {"email": "dup@example.com", "password": "wrong-password"}
    assert api.post("/auth/login", json=wrong).status_code == 401


def test_short_password_is_rejected(api):
    body = {"name": "Test", "email": "short@example.com", "password": "abc"}
    assert api.post("/auth/signup", json=body).status_code == 422


def test_hashes_made_by_passlib_still_work():
    from utils.security import verify_password

    # passlib.hash.bcrypt of "secret12", the format already in the database
    old_hash = "$2b$12$vywB1YZEZJx9E.C7cIgEa.vwlVB5.quPw92x1SUOQGe82x8AQkDWa"
    assert verify_password("secret12", old_hash)
    assert not verify_password("secret13", old_hash)
