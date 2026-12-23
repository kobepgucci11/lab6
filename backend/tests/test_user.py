import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from user_backend.__main__ import app
from user_backend.models.base import Base
from user_backend.models.user import User
import importlib
user_router = importlib.import_module("user_backend.routers.user")


@pytest.fixture()
def client(monkeypatch):
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    TestSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    class TestDatabase:
        def __init__(self, url=None):
            self.engine = engine
            self.maker = TestSession
            self.session = None

        def __enter__(self):
            self.session = self.maker()
            return self.session

        def __exit__(self, exc_type, exc_val, exc_tb):
            if exc_type is not None:
                self.session.rollback()
            else:
                self.session.commit()
            self.session.close()
            self.session = None
            return False

    monkeypatch.setattr(user_router, "Database", TestDatabase)

    with TestClient(app) as c:
        yield c


def test_create_and_get_user(client):
    resp = client.post(
        "/api/v1/users/",
        json={"name": "Alice", "age": 30, "male": False},
    )
    assert resp.status_code == 201
    user_id = resp.json()
    assert isinstance(user_id, int)

    resp = client.get(f"/api/v1/users/{user_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Alice"
    assert data["age"] == 30
    assert data["male"] is False


def test_get_nonexistent_user(client):
    resp = client.get("/api/v1/users/999")
    assert resp.status_code == 404
    assert resp.json()["detail"] == "User not found"


def test_list_users(client):
    client.post("/api/v1/users/", json={"name": "Bob", "age": 20, "male": True})
    client.post("/api/v1/users/", json={"name": "Carol", "age": 25, "male": False})

    resp = client.get("/api/v1/users/")
    assert resp.status_code == 200
    names = {u["name"] for u in resp.json()}
    assert {"Bob", "Carol"}.issubset(names)


def test_update_user(client):
    user_id = client.post(
        "/api/v1/users/", json={"name": "Dan", "age": 40, "male": True}
    ).json()

    resp = client.put(
        f"/api/v1/users/{user_id}",
        json={"name": "Daniel", "age": 41},
    )
    assert resp.status_code == 204

    resp = client.get(f"/api/v1/users/{user_id}")
    assert resp.status_code == 200
    data = resp.json()
    assert data["name"] == "Daniel"
    assert data["age"] == 41


