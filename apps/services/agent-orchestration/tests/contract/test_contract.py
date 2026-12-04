"""Contract tests for agent-orchestration."""

from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_health_contract() -> None:
    resp = client.get('/healthz')
    assert resp.status_code == 200
    body = resp.json()
    assert body['status'] == 'ok'
    assert body['service'] == 'agent-orchestration'
