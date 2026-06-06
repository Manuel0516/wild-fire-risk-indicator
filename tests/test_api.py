import pytest


fastapi = pytest.importorskip("fastapi")

from fastapi.testclient import TestClient  # noqa: E402
from wildfire_risk_indicator.api import app  # noqa: E402


def test_health_endpoint():
    client = TestClient(app)
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json()["status"] == "ok"
    assert response.json()["model_status"] == "not_trained"


def test_predict_endpoint_not_trained():
    client = TestClient(app)
    payload = {
        "rows": [
            {
                "lat": 35.7,
                "lon": -5.8,
                "period_start": "2024-07-02",
                "soil_moisture_mean": 0.1,
                "soil_moisture_min": 0.1,
                "soil_moisture_max": 0.2,
                "smap_n_observations": 1,
                "t2m_mean": 25.0,
                "t2m_max": 32.0,
                "wind_mean": 3.0,
                "wind_max": 6.0,
                "precipitation_total": 0.0,
                "humidity_mean": 50.0,
                "power_n_observations": 3,
            }
        ]
    }

    response = client.post("/predict", json=payload)

    assert response.status_code == 200
    assert response.json()["model_status"] == "not_trained"
    assert response.json()["rows_received"] == 1
