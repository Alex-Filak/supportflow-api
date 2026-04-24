from tests.conftest import auth_headers, register_user, token_for


def test_admin_can_create_category(client, admin_token):
    response = client.post(
        "/categories",
        json={"name": "Technical Issue", "description": "Bugs"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201


def test_non_admin_cannot_create_category(client, client_token):
    response = client.post(
        "/categories",
        json={"name": "Forbidden", "description": "No"},
        headers=auth_headers(client_token),
    )
    assert response.status_code == 403


def test_list_categories_works(client, admin_token, category_id):
    response = client.get("/categories", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert response.json()[0]["id"] == category_id


def test_get_category_by_id_works(client, admin_token, category_id):
    response = client.get(f"/categories/{category_id}", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert response.json()["name"] == "Billing"


def test_update_category_works_for_admin(client, admin_token, category_id):
    response = client.patch(
        f"/categories/{category_id}",
        json={"description": "Updated"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["description"] == "Updated"


def test_delete_category_works_for_admin(client, admin_token, category_id):
    response = client.delete(f"/categories/{category_id}", headers=auth_headers(admin_token))
    assert response.status_code == 204


def test_getting_missing_category_returns_404(client):
    register_user(client, "reader@example.com")
    token = token_for(client, "reader@example.com")
    response = client.get("/categories/999", headers=auth_headers(token))
    assert response.status_code == 404
