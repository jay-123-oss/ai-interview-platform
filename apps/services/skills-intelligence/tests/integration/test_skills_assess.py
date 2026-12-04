"""Integration tests for skills-intelligence service."""
import pytest
from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)


def test_health_endpoints():
    """Test that health and readiness endpoints work."""
    r = client.get("/healthz")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"

    r = client.get("/readyz")
    assert r.status_code == 200
    assert r.json()["status"] == "ready"


def test_assess_skills_endpoint():
    """Test the assess skills endpoint."""
    response = client.post(
        "/v1/assess-skills",
        json={
            "candidate_id": "candidate_001",
            "claimed_skills": [
                {"name": "python", "proficiency": 0.8, "category": "programming"},
                {"name": "javascript", "proficiency": 0.6, "category": "programming"},
            ],
            "demonstrated_skills": [
                {"name": "python", "proficiency": 0.9, "category": "programming"},
            ],
            "verified_skills": [
                {"name": "python", "proficiency": 0.85, "category": "programming"},
            ],
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert "candidate_id" in data
    assert "claimed_skills" in data
    assert "demonstrated_skills" in data
    assert "verified_skills" in data
    assert "coverage_gaps" in data


def test_consolidate_skills_endpoint():
    """Test the consolidate skills endpoint."""
    response = client.post(
        "/v1/consolidate",
        json={
            "candidate_id": "candidate_001",
            "resume_skills": [
                {"name": "python", "proficiency": 0.8, "category": "programming"},
            ],
            "interview_evidence": [
                {"skill_name": "python", "proficiency": 0.9, "category": "programming", "method": "technical_interview"}
            ],
            "reference_validations": [
                {"skill_name": "python", "proficiency": 0.85, "category": "programming", "source": "reference_check", "verified_at": "2024-01-01T00:00:00"}
            ],
        }
    )
    assert response.status_code == 200
    data = response.json()
    assert data["candidate_id"] == "candidate_001"
    assert "claimed_skills" in data
    assert "demonstrated_skills" in data
    assert "verified_skills" in data