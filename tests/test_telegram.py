from unittest.mock import Mock

from app.models import Category, Ticket, TicketPriority, TicketStatus, User, UserRole
from app.services.telegram import send_ticket_assigned_message


def make_agent(chat_id="123456789"):
    return User(
        id=10,
        email="agent@example.com",
        full_name="Agent",
        role=UserRole.support_agent,
        telegram_chat_id=chat_id,
    )


def make_ticket():
    return Ticket(
        id=12,
        title="Payment failed",
        description="Payment error",
        priority=TicketPriority.high,
        status=TicketStatus.in_progress,
        complexity=3,
        client_id=1,
        category_id=2,
        category=Category(id=2, name="Billing", description="Billing help"),
    )


def test_notification_service_skips_when_disabled(monkeypatch):
    monkeypatch.setenv("ENABLE_TELEGRAM_NOTIFICATIONS", "false")
    post_mock = Mock()
    monkeypatch.setattr("app.services.telegram.httpx.post", post_mock)

    result = send_ticket_assigned_message(make_agent(), make_ticket(), "Billing")

    assert result is False
    post_mock.assert_not_called()


def test_notification_service_skips_when_token_missing(monkeypatch):
    monkeypatch.setenv("ENABLE_TELEGRAM_NOTIFICATIONS", "true")
    monkeypatch.delenv("TELEGRAM_BOT_TOKEN", raising=False)
    post_mock = Mock()
    monkeypatch.setattr("app.services.telegram.httpx.post", post_mock)

    result = send_ticket_assigned_message(make_agent(), make_ticket(), "Billing")

    assert result is False
    post_mock.assert_not_called()


def test_notification_service_skips_when_agent_has_no_telegram_chat_id(monkeypatch):
    monkeypatch.setenv("ENABLE_TELEGRAM_NOTIFICATIONS", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    post_mock = Mock()
    monkeypatch.setattr("app.services.telegram.httpx.post", post_mock)

    result = send_ticket_assigned_message(make_agent(chat_id=None), make_ticket(), "Billing")

    assert result is False
    post_mock.assert_not_called()


def test_notification_service_sends_message_successfully(monkeypatch):
    monkeypatch.setenv("ENABLE_TELEGRAM_NOTIFICATIONS", "true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN", "token")
    response = Mock(status_code=200)
    post_mock = Mock(return_value=response)
    monkeypatch.setattr("app.services.telegram.httpx.post", post_mock)

    result = send_ticket_assigned_message(make_agent(), make_ticket(), "Billing")

    assert result is True
    post_mock.assert_called_once()
    url = post_mock.call_args.args[0]
    payload = post_mock.call_args.kwargs["json"]
    assert url == "https://api.telegram.org/bottoken/sendMessage"
    assert payload["chat_id"] == "123456789"
    assert "Ticket #12: Payment failed" in payload["text"]
    assert "Category: Billing" in payload["text"]
