"""Automated pytest suite for URL Guard DevOps backend."""

import os
import tempfile
from pathlib import Path

os.environ["URL_GUARD_DB_PATH"] = str(Path(tempfile.gettempdir()) / "test_url_guard_devops.db")

from fastapi.testclient import TestClient

from app import app
from database import init_db
from url_feature_extractor import FEATURE_NAMES, extract_features_vector

init_db()
client = TestClient(app)


def test_feature_vector_length() -> None:
    vec = extract_features_vector("https://example.com/login?next=/home")
    assert len(vec) == len(FEATURE_NAMES)


def test_health_and_dashboard_and_metrics() -> None:
    assert client.get("/").status_code == 200
    health = client.get("/health")
    assert health.status_code == 200
    assert health.json()["status"] == "ok"
    assert client.get("/metrics").status_code == 200


def test_auth_and_rules_crud_and_predict() -> None:
    reg = client.post("/auth/register", json={"username": "devops_tester", "password": "secret123"})
    assert reg.status_code in (201, 409)

    login = client.post("/auth/login", json={"username": "devops_tester", "password": "secret123"})
    assert login.status_code == 200
    token = login.json()["access_token"]
    headers = {"Authorization": f"Bearer {token}"}

    created = client.post(
        "/rules",
        json={"pattern": "custom-phish-test.tk", "action": "block", "reason": "Test block rule"},
        headers=headers,
    )
    if created.status_code == 201:
        rule_id = created.json()["id"]
    else:
        rule_id = client.get("/rules").json()[0]["id"]

    pred = client.post("/predict", json={"url": "https://custom-phish-test.tk/login"})
    assert pred.status_code == 200
    assert pred.json()["prediction"] == "malicious"

    upd = client.put(
        f"/rules/{rule_id}",
        json={"action": "allow", "reason": "Updated allow rule"},
        headers=headers,
    )
    assert upd.status_code == 200
    assert upd.json()["action"] == "allow"

    assert client.delete(f"/rules/{rule_id}", headers=headers).status_code == 200


def test_predict_safe_and_malicious() -> None:
    safe_resp = client.post("/predict", json={"url": "https://docs.python.org/3/library/json.html"})
    assert safe_resp.status_code == 200
    assert safe_resp.json()["prediction"] == "safe"

    mal_resp = client.post(
        "/predict",
        json={"url": "http://192.168.1.10/paypal/login/verify-account.php?urgent=1"},
    )
    assert mal_resp.status_code == 200
    assert mal_resp.json()["prediction"] == "malicious"
