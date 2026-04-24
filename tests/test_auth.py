from tests.conftest import auth_headers, register_user, token_for


def test_user_registration_works(client):
    response = register_user(client, "new@example.com")
    assert response.status_code == 201
    assert response.json()["email"] == "new@example.com"
    assert "hashed_password" not in response.json()


def test_duplicate_email_registration_fails(client):
    register_user(client, "dupe@example.com")
    response = register_user(client, "dupe@example.com")
    assert response.status_code == 409


def test_login_with_valid_credentials_returns_token(client):
    register_user(client, "login@example.com")
    token = token_for(client, "login@example.com")
    assert token


def test_login_with_invalid_password_fails(client):
    register_user(client, "badlogin@example.com")
    response = client.post("/auth/login", data={"username": "badlogin@example.com", "password": "wrong"})
    assert response.status_code == 401


def test_get_users_me_works_with_token(client):
    register_user(client, "me@example.com")
    token = token_for(client, "me@example.com")
    response = client.get("/users/me", headers=auth_headers(token))
    assert response.status_code == 200
    assert response.json()["email"] == "me@example.com"


def test_get_users_me_fails_without_token(client):
    response = client.get("/users/me")
    assert response.status_code == 401
