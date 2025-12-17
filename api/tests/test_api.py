import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from main import app
from database import Base, get_db

# Test database setup
SQLALCHEMY_DATABASE_URL = "sqlite:///:memory:"

engine = create_engine(
    SQLALCHEMY_DATABASE_URL,
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_get_db


@pytest.fixture(autouse=True)
def setup_database():
    Base.metadata.create_all(bind=engine)
    yield
    Base.metadata.drop_all(bind=engine)


@pytest.fixture
def client():
    return TestClient(app)


class TestHealthCheck:
    def test_health_check(self, client):
        response = client.get("/health")
        assert response.status_code == 200
        assert response.json() == {"status": "healthy"}


class TestFlagCRUD:
    def test_create_flag(self, client):
        response = client.post(
            "/flags",
            json={"key": "test_flag", "description": "Test flag description"},
            headers={"X-Actor-Id": "test-user"}
        )
        assert response.status_code == 201
        data = response.json()
        assert data["key"] == "test_flag"
        assert data["description"] == "Test flag description"
        assert len(data["rules"]) == 3  # dev, staging, prod

    def test_create_flag_duplicate(self, client):
        client.post("/flags", json={"key": "test_flag"})
        response = client.post("/flags", json={"key": "test_flag"})
        assert response.status_code == 400
        assert "already exists" in response.json()["detail"]

    def test_get_flags(self, client):
        client.post("/flags", json={"key": "flag1"})
        client.post("/flags", json={"key": "flag2"})

        response = client.get("/flags")
        assert response.status_code == 200
        assert len(response.json()) == 2

    def test_get_flag_by_key(self, client):
        client.post("/flags", json={"key": "test_flag"})

        response = client.get("/flags/test_flag")
        assert response.status_code == 200
        assert response.json()["key"] == "test_flag"

    def test_get_flag_not_found(self, client):
        response = client.get("/flags/nonexistent")
        assert response.status_code == 404

    def test_delete_flag(self, client):
        client.post("/flags", json={"key": "test_flag"})

        response = client.delete("/flags/test_flag")
        assert response.status_code == 204

        response = client.get("/flags/test_flag")
        assert response.status_code == 404


class TestFlagRules:
    def test_update_flag_rule(self, client):
        client.post("/flags", json={"key": "test_flag"})

        response = client.patch(
            "/flags/test_flag/rules?env=dev",
            json={"enabled": True, "rollout_percent": 50}
        )
        assert response.status_code == 200
        data = response.json()
        assert data["enabled"] is True
        assert data["rollout_percent"] == 50

    def test_update_allowlist(self, client):
        client.post("/flags", json={"key": "test_flag"})

        response = client.patch(
            "/flags/test_flag/rules?env=prod",
            json={"allowlist": ["user1", "user2"]}
        )
        assert response.status_code == 200
        assert response.json()["allowlist"] == ["user1", "user2"]


class TestAudit:
    def test_audit_log_created(self, client):
        client.post(
            "/flags",
            json={"key": "test_flag"},
            headers={"X-Actor-Id": "admin"}
        )

        response = client.get("/flags/test_flag/audit")
        assert response.status_code == 200
        audits = response.json()
        assert len(audits) >= 1
        assert audits[0]["action"] == "create"
        assert audits[0]["actor_id"] == "admin"

    def test_audit_log_updated(self, client):
        client.post("/flags", json={"key": "test_flag"})
        client.patch(
            "/flags/test_flag/rules?env=dev",
            json={"enabled": True},
            headers={"X-Actor-Id": "admin"}
        )

        response = client.get("/flags/test_flag/audit")
        audits = response.json()
        assert len(audits) >= 2


class TestSDK:
    def test_get_sdk_flags(self, client):
        client.post("/flags", json={"key": "feature_a"})
        client.patch(
            "/flags/feature_a/rules?env=prod",
            json={"enabled": True, "rollout_percent": 100}
        )

        response = client.get("/sdk/flags?env=prod")
        assert response.status_code == 200
        flags = response.json()
        assert len(flags) == 1
        assert flags[0]["key"] == "feature_a"
        assert flags[0]["enabled"] is True

    def test_evaluate_flag_enabled(self, client):
        client.post("/flags", json={"key": "test_flag"})
        client.patch(
            "/flags/test_flag/rules?env=prod",
            json={"enabled": True, "rollout_percent": 100}
        )

        response = client.post(
            "/sdk/flags/test_flag/evaluate?env=prod",
            json={"user_id": "user123"}
        )
        assert response.status_code == 200
        assert response.json()["enabled"] is True

    def test_evaluate_flag_disabled(self, client):
        client.post("/flags", json={"key": "test_flag"})

        response = client.post(
            "/sdk/flags/test_flag/evaluate?env=prod",
            json={"user_id": "user123"}
        )
        assert response.status_code == 200
        assert response.json()["enabled"] is False

    def test_evaluate_flag_allowlist(self, client):
        client.post("/flags", json={"key": "test_flag"})
        client.patch(
            "/flags/test_flag/rules?env=prod",
            json={"enabled": True, "rollout_percent": 0, "allowlist": ["vip_user"]}
        )

        # User in allowlist should get True
        response = client.post(
            "/sdk/flags/test_flag/evaluate?env=prod",
            json={"user_id": "vip_user"}
        )
        assert response.json()["enabled"] is True

        # User not in allowlist should get False (0% rollout)
        response = client.post(
            "/sdk/flags/test_flag/evaluate?env=prod",
            json={"user_id": "regular_user"}
        )
        assert response.json()["enabled"] is False
