from tests.conftest import auth_headers, register_user
from tests.test_tickets import create_ticket
from app.services.telegram import TelegramNotificationError


def add_skill(client, admin_token, agent_id, category_id, level):
    response = client.post(
        f"/agents/{agent_id}/skills",
        json={"category_id": category_id, "skill_level": level},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text


def test_ticket_is_assigned_to_best_matching_agent(client, admin_token, client_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, agent_id, category_id, 5)
    ticket = create_ticket(client, client_token, category_id, priority="high")
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    assert response.status_code == 200
    assert response.json()["assigned_agent_id"] == agent_id


def test_agent_with_higher_skill_is_preferred(client, admin_token, client_token, category_id):
    low_agent = register_user(client, "low@example.com", role="support_agent").json()["id"]
    high_agent = register_user(client, "high@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, low_agent, category_id, 2)
    add_skill(client, admin_token, high_agent, category_id, 5)
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    assert response.json()["assigned_agent_id"] == high_agent


def test_overloaded_agent_is_penalized(client, admin_token, client_token, category_id):
    overloaded = register_user(client, "busy@example.com", role="support_agent").json()["id"]
    available = register_user(client, "free@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, overloaded, category_id, 5)
    add_skill(client, admin_token, available, category_id, 4)
    for index in range(5):
        ticket = create_ticket(client, client_token, category_id, title=f"Busy {index}", priority="critical")
        client.patch(
            f"/tickets/{ticket['id']}",
            json={"assigned_agent_id": overloaded, "status": "in_progress"},
            headers=auth_headers(admin_token),
        )
    target = create_ticket(client, client_token, category_id, title="Target")
    response = client.post(f"/tickets/{target['id']}/auto-assign", headers=auth_headers(admin_token))
    assert response.json()["assigned_agent_id"] == available


def test_agent_without_matching_category_skill_is_ignored(client, admin_token, client_token, category_id):
    other_category = client.post(
        "/categories",
        json={"name": "Delivery", "description": "Shipping"},
        headers=auth_headers(admin_token),
    ).json()["id"]
    wrong_agent = register_user(client, "wrong@example.com", role="support_agent").json()["id"]
    right_agent = register_user(client, "right@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, wrong_agent, other_category, 5)
    add_skill(client, admin_token, right_agent, category_id, 2)
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    assert response.json()["assigned_agent_id"] == right_agent


def test_ticket_status_becomes_in_progress_after_assignment(client, admin_token, client_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, agent_id, category_id, 5)
    ticket = create_ticket(client, client_token, category_id)
    client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    response = client.get(f"/tickets/{ticket['id']}", headers=auth_headers(admin_token))
    assert response.json()["status"] == "in_progress"


def test_endpoint_returns_useful_scoring_details(client, admin_token, client_token, category_id):
    agent_id = register_user(client, "agent@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, agent_id, category_id, 5)
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    data = response.json()
    assert "score" in data
    assert data["details"]["skill_level"] == 5
    assert "complexity_penalty" in data["details"]


def test_error_is_returned_if_no_suitable_agent_exists(client, admin_token, client_token, category_id):
    ticket = create_ticket(client, client_token, category_id)
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))
    assert response.status_code == 404


def test_assignment_still_succeeds_if_telegram_fails(
    client, admin_token, client_token, category_id, monkeypatch
):
    agent_id = register_user(client, "notifyfail@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, agent_id, category_id, 5)
    ticket = create_ticket(client, client_token, category_id)

    def fail_notification(*args, **kwargs):
        raise TelegramNotificationError("boom")

    monkeypatch.setattr("app.routers.assignment.send_ticket_assigned_message", fail_notification)
    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))

    assert response.status_code == 200
    assert response.json()["assigned_agent_id"] == agent_id
    assert response.json()["telegram_notification_sent"] is False


def test_assignment_response_includes_telegram_notification_sent(
    client, admin_token, client_token, category_id, monkeypatch
):
    agent_id = register_user(client, "notifysuccess@example.com", role="support_agent").json()["id"]
    add_skill(client, admin_token, agent_id, category_id, 5)
    ticket = create_ticket(client, client_token, category_id)
    monkeypatch.setattr("app.routers.assignment.send_ticket_assigned_message", lambda *args, **kwargs: True)

    response = client.post(f"/tickets/{ticket['id']}/auto-assign", headers=auth_headers(admin_token))

    assert response.status_code == 200
    assert response.json()["telegram_notification_sent"] is True
