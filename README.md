# SupportFlow API

SupportFlow API is a FastAPI REST backend for a technical support ticket system. It lets clients create support tickets, support agents work on assigned tickets, and admins manage categories, agent skills, and automatic ticket assignment.

## Problem Solved

Small support teams need a simple way to track tickets and assign work to agents based on skills, ticket urgency, complexity, and current workload. This API provides that workflow with role-based access control and a local SQLite database for easy launch.

## Main Features

- JWT authentication with Swagger Authorize support
- Roles: `client`, `support_agent`, `admin`
- Category CRUD for admins
- Ticket CRUD with owner, assigned agent, and admin permissions
- Ticket comments with access control
- Agent skill management for admins
- Ticket filtering and sorting
- Automatic best-agent assignment algorithm
- Static browser UI at `/`
- Pytest test suite using FastAPI `TestClient`

## Database Schema Overview

- `users`: account data, hashed passwords, roles, active status
- `categories`: ticket categories such as Billing and Technical Issue
- `tickets`: support requests linked to a client, category, and optional assigned agent
- `agent_skills`: agent/category skill levels, unique per agent and category
- `ticket_comments`: comments linked to tickets and authors

The tables are connected with SQLAlchemy relationships and foreign keys.

## Assignment Algorithm

`POST /tickets/{ticket_id}/auto-assign` evaluates support agents who have a skill for the ticket category.

Score formula:

```text
score = skill_level * 10
        - active_tickets * 2
        - urgent_tickets * 3
        + priority_bonus
        - complexity_penalty
```

Priority bonuses are `low=1`, `medium=3`, `high=5`, and `critical=8`. Complexity penalty is `max(0, ticket.complexity - skill_level) * 4`. The highest-scoring agent is assigned and the ticket status becomes `in_progress`.

## Installation

```bash
cd supportflow-api
docker compose up
```

Docker Compose builds the image, installs dependencies, creates or reuses the SQLite database volume, seeds demo data, and starts the API.

## Launch

```bash
docker compose up
```

Open:

- API docs: `http://127.0.0.1:8000/docs`
- Browser UI: `http://127.0.0.1:8000/`
- Health check: `http://127.0.0.1:8000/health`

## Seed Data

```bash
docker compose up
```

The seed script runs automatically when the API container starts. It is safe to run multiple times.

## Demo Users

- `admin@example.com` / `admin123` / `admin`
- `client@example.com` / `client123` / `client`
- `agent1@example.com` / `agent123` / `support_agent`
- `agent2@example.com` / `agent123` / `support_agent`
- `agent3@example.com` / `agent123` / `support_agent`

## API Examples

Register:

```bash
curl -X POST http://127.0.0.1:8000/auth/register \
  -H "Content-Type: application/json" \
  -d '{"email":"new@example.com","password":"secret123","full_name":"New User","role":"client"}'
```

Login:

```bash
curl -X POST http://127.0.0.1:8000/auth/login \
  -H "Content-Type: application/x-www-form-urlencoded" \
  -d "username=admin@example.com&password=admin123"
```

Create ticket:

```bash
curl -X POST http://127.0.0.1:8000/tickets \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"title":"Cannot log in","description":"Password reset does not work","priority":"high","complexity":3,"category_id":3}'
```

Auto-assign:

```bash
curl -X POST http://127.0.0.1:8000/tickets/1/auto-assign \
  -H "Authorization: Bearer TOKEN"
```

## UI Usage

1. Run the app and open `http://127.0.0.1:8000/`.
2. Log in with a demo user.
3. Create categories as admin if needed.
4. Create tickets as a client or admin.
5. Load tickets and use the Auto-assign button as admin.
6. Add comments for accessible tickets.

## Manual Testing UI

Open `http://127.0.0.1:8000/` after running `docker compose up`. Use the quick login buttons for admin, client, and demo agents. A typical demo flow is: log in as admin, create or list categories, create agent skills, log in as client to create a ticket, log back in as admin, run auto-assignment, and inspect the `telegram_notification_sent` field in the response. Use `/docs` for detailed Swagger API testing.

## Telegram Notification Integration

Telegram notifications are optional. When enabled, SupportFlow sends a Telegram Bot API `sendMessage` notification to the support agent after a ticket is successfully auto-assigned. Ticket assignment still works if Telegram is disabled, not configured, or temporarily unavailable.

Setup:

1. Create a Telegram bot with BotFather.
2. Get the bot token.
3. Send a message to the bot from the target Telegram account.
4. Get the target `chat_id`, for example with Telegram Bot API `getUpdates`.
5. Set environment variables before running Compose:

```bash
export TELEGRAM_BOT_TOKEN=your_token_here
export ENABLE_TELEGRAM_NOTIFICATIONS=true
docker compose up
```

6. Add `telegram_chat_id` to a support agent profile. Agents can update their own profile with:

```bash
curl -X PATCH http://127.0.0.1:8000/users/me \
  -H "Authorization: Bearer TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"telegram_chat_id":"123456789"}'
```

Example notification text:

```text
🎫 New ticket assigned

Ticket #12: Payment failed
Priority: high
Status: in_progress
Category: Billing
```

## Tests and Coverage

```bash
docker compose run --rm api pytest tests/
docker compose run --rm api pytest --cov=app tests/
```

The goal is at least 70% coverage.

## Pylint

```bash
docker compose run --rm api sh -c "pylint app > pylint.txt"
```

Target score is 8.0 or higher.

## Author

Student project: SupportFlow API.
