from tests.conftest import auth_headers, register_user, token_for
from tests.test_tickets import create_ticket


def test_ticket_owner_can_add_comment(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(
        f"/tickets/{ticket['id']}/comments",
        json={"text": "Owner note"},
        headers=auth_headers(client_token),
    )
    assert response.status_code == 201


def test_assigned_agent_can_add_comment(client, admin_token, client_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    agent_token = token_for(client, "agent@example.com")
    ticket = create_ticket(client, client_token, category_id)
    client.patch(f"/tickets/{ticket['id']}", json={"assigned_agent_id": agent_id}, headers=auth_headers(admin_token))
    response = client.post(
        f"/tickets/{ticket['id']}/comments",
        json={"text": "Agent note"},
        headers=auth_headers(agent_token),
    )
    assert response.status_code == 201


def test_unrelated_user_cannot_add_comment(client, client_token, category_id):
    register_user(client, "other@example.com")
    other_token = token_for(client, "other@example.com")
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(
        f"/tickets/{ticket['id']}/comments",
        json={"text": "No access"},
        headers=auth_headers(other_token),
    )
    assert response.status_code == 403


def test_comments_can_be_listed(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    client.post(f"/tickets/{ticket['id']}/comments", json={"text": "First"}, headers=auth_headers(client_token))
    response = client.get(f"/tickets/{ticket['id']}/comments", headers=auth_headers(client_token))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_comment_author_can_delete_own_comment(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    comment = client.post(
        f"/tickets/{ticket['id']}/comments", json={"text": "Delete me"}, headers=auth_headers(client_token)
    ).json()
    response = client.delete(f"/comments/{comment['id']}", headers=auth_headers(client_token))
    assert response.status_code == 204


def test_admin_can_delete_any_comment(client, admin_token, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    comment = client.post(
        f"/tickets/{ticket['id']}/comments", json={"text": "Admin delete"}, headers=auth_headers(client_token)
    ).json()
    response = client.delete(f"/comments/{comment['id']}", headers=auth_headers(admin_token))
    assert response.status_code == 204
