from fastapi.testclient import TestClient

from api.app import app


def test_health_and_version():
    with TestClient(app) as client:
        assert client.get("/health").json()["status"] == "ok"
        assert client.get("/version").json()["model_version"] == "1.0.0"


def test_positive_review_prediction():
    with TestClient(app) as client:
        response = client.post("/predict", json={"review": "Excellent product, very happy with the quality"})
    assert response.status_code == 200
    assert response.json()["prediction"] in {"Positive", "Negative"}
    assert 0 <= response.json()["confidence"] <= 1
    assert response.json()["model_version"] == "1.0.0"


def test_negative_review_prediction():
    with TestClient(app) as client:
        response = client.post("/predict", json={"review": "Terrible quality, a waste of money"})
    assert response.status_code == 200
    assert response.json()["prediction"] in {"Positive", "Negative"}


def test_blank_review_is_rejected():
    with TestClient(app) as client:
        response = client.post("/predict", json={"review": "   "})
    assert response.status_code == 422


def test_missing_body_is_rejected():
    with TestClient(app) as client:
        assert client.post("/predict").status_code == 422


def test_extra_fields_are_rejected():
    with TestClient(app) as client:
        response = client.post("/predict", json={"review": "Good", "rating": 5})
    assert response.status_code == 422
