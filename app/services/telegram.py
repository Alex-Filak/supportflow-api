import httpx

from app.config import settings
from app.models import Ticket, User


class TelegramNotificationError(Exception):
    pass


def send_ticket_assigned_message(
    agent: User, ticket: Ticket, category_name: str | None = None
) -> bool:
    if not settings.ENABLE_TELEGRAM_NOTIFICATIONS:
        return False
    if not settings.TELEGRAM_BOT_TOKEN:
        return False
    if not agent.telegram_chat_id:
        return False

    category_line = f"\nCategory: {category_name}" if category_name else ""
    text = (
        "🎫 New ticket assigned\n\n"
        f"Ticket #{ticket.id}: {ticket.title}\n"
        f"Priority: {ticket.priority.value}\n"
        f"Status: {ticket.status.value}"
        f"{category_line}"
    )
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    response = httpx.post(
        url,
        json={"chat_id": agent.telegram_chat_id, "text": text},
        timeout=5,
    )
    if response.status_code >= 400:
        raise TelegramNotificationError("Telegram sendMessage request failed")
    return True
