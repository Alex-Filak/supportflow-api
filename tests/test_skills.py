from tests.conftest import auth_headers, register_user


def create_skill(client, admin_token, agent_id, category_id, level=5):
    return client.post(
        f"/agents/{agent_id}/skills",
        json={"category_id": category_id, "skill_level": level},
        headers=auth_headers(admin_token),
    )


def test_admin_can_create_skill_for_support_agent(client, admin_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    response = create_skill(client, admin_token, agent_id, category_id)
    assert response.status_code == 201
    assert response.json()["skill_level"] == 5


def test_non_admin_cannot_create_skill(client, client_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    response = client.post(
        f"/agents/{agent_id}/skills",
        json={"category_id": category_id, "skill_level": 5},
        headers=auth_headers(client_token),
    )
    assert response.status_code == 403


def test_skill_level_must_be_between_1_and_5(client, admin_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    response = create_skill(client, admin_token, agent_id, category_id, level=6)
    assert response.status_code == 422


def test_cannot_create_skill_for_user_who_is_not_support_agent(client, admin_token, category_id):
    user_id = register_user(client, "client2@example.com").json()["id"]
    response = create_skill(client, admin_token, user_id, category_id)
    assert response.status_code == 400


def test_duplicate_skill_for_same_agent_and_category_fails(client, admin_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    create_skill(client, admin_token, agent_id, category_id)
    response = create_skill(client, admin_token, agent_id, category_id)
    assert response.status_code == 409


def test_skill_update_works(client, admin_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    skill_id = create_skill(client, admin_token, agent_id, category_id).json()["id"]
    response = client.patch(
        f"/skills/{skill_id}",
        json={"skill_level": 3},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 200
    assert response.json()["skill_level"] == 3


def test_skill_delete_works(client, admin_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    skill_id = create_skill(client, admin_token, agent_id, category_id).json()["id"]
    response = client.delete(f"/skills/{skill_id}", headers=auth_headers(admin_token))
    assert response.status_code == 204
