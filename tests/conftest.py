import os
import sys

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app.database import Base, get_db
from app.main import app


SQLALCHEMY_DATABASE_URL = "sqlite:///./test.db"
engine = create_engine(SQLALCHEMY_DATABASE_URL, connect_args={"check_same_thread": False})
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def reset_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


@pytest.fixture
def client():
    return TestClient(app)


def register_user(client, email, password="password123", role="client", full_name="Test User"):
    response = client.post(
        "/auth/register",
        json={"email": email, "password": password, "role": role, "full_name": full_name},
    )
    return response


def token_for(client, email, password="password123"):
    response = client.post("/auth/login", data={"username": email, "password": password})
    assert response.status_code == 200, response.text
    return response.json()["access_token"]


def auth_headers(token):
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def admin_token(client):
    register_user(client, "admin@example.com", role="admin", full_name="Admin")
    return token_for(client, "admin@example.com")


@pytest.fixture
def client_token(client):
    register_user(client, "client@example.com", role="client", full_name="Client")
    return token_for(client, "client@example.com")


@pytest.fixture
def agent_token(client):
    register_user(client, "agent@example.com", role="support_agent", full_name="Agent")
    return token_for(client, "agent@example.com")


@pytest.fixture
def category_id(client, admin_token):
    response = client.post(
        "/categories",
        json={"name": "Billing", "description": "Invoices"},
        headers=auth_headers(admin_token),
    )
    assert response.status_code == 201, response.text
    return response.json()["id"]
