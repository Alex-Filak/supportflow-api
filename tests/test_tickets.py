from tests.conftest import auth_headers, register_user, token_for


def create_ticket(client, token, category_id, title="Need help", priority="medium"):
    response = client.post(
        "/tickets",
        json={
            "title": title,
            "description": "Something needs support",
            "priority": priority,
            "complexity": 3,
            "category_id": category_id,
        },
        headers=auth_headers(token),
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_client_can_create_ticket(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    assert ticket["client_id"]


def test_client_can_view_own_ticket(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    response = client.get(f"/tickets/{ticket['id']}", headers=auth_headers(client_token))
    assert response.status_code == 200


def test_client_cannot_view_another_clients_ticket(client, category_id):
    register_user(client, "client1@example.com")
    register_user(client, "client2@example.com")
    token1 = token_for(client, "client1@example.com")
    token2 = token_for(client, "client2@example.com")
    ticket = create_ticket(client, token1, category_id)
    response = client.get(f"/tickets/{ticket['id']}", headers=auth_headers(token2))
    assert response.status_code == 403


def test_admin_can_view_all_tickets(client, admin_token, client_token, category_id):
    create_ticket(client, client_token, category_id)
    response = client.get("/tickets", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_support_agent_can_view_assigned_ticket(client, admin_token, client_token, category_id):
    register_user(client, "agent1@example.com", role="support_agent")
    agent_id = client.post(
        "/auth/register",
        json={
            "email": "agent2@example.com",
            "password": "password123",
            "role": "support_agent",
            "full_name": "Agent Two",
        },
    ).json()["id"]
    token = token_for(client, "agent2@example.com")
    ticket = create_ticket(client, client_token, category_id)
    client.patch(
        f"/tickets/{ticket['id']}",
        json={"assigned_agent_id": agent_id},
        headers=auth_headers(admin_token),
    )
    response = client.get(f"/tickets/{ticket['id']}", headers=auth_headers(token))
    assert response.status_code == 200


def test_ticket_update_works_with_correct_role(client, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    response = client.patch(
        f"/tickets/{ticket['id']}",
        json={"title": "Updated title"},
        headers=auth_headers(client_token),
    )
    assert response.status_code == 200
    assert response.json()["title"] == "Updated title"


def test_unauthorized_ticket_access_is_forbidden(client, category_id):
    register_user(client, "owner@example.com")
    register_user(client, "other@example.com")
    owner_token = token_for(client, "owner@example.com")
    other_token = token_for(client, "other@example.com")
    ticket = create_ticket(client, owner_token, category_id)
    response = client.patch(
        f"/tickets/{ticket['id']}",
        json={"status": "closed"},
        headers=auth_headers(other_token),
    )
    assert response.status_code == 403


def test_ticket_filtering_by_status_works(client, admin_token, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    client.patch(f"/tickets/{ticket['id']}", json={"status": "resolved"}, headers=auth_headers(admin_token))
    response = client.get("/tickets?status=resolved", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert len(response.json()) == 1


def test_ticket_filtering_by_priority_works(client, admin_token, client_token, category_id):
    create_ticket(client, client_token, category_id, priority="critical")
    response = client.get("/tickets?priority=critical", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert response.json()[0]["priority"] == "critical"
