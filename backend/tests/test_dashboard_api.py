from fastapi.testclient import TestClient

from app.main import app
from app.api import dashboard


def test_dashboard_analytics_success(monkeypatch):
    expected_data = {
        "total_transactions": 100,
        "total_amount": 25000.0,
        "average_transaction_amount": 250.0,
        "total_steps": 10,
        "transaction_types": [
            {
                "transaction_type": "CASH_OUT",
                "transaction_count": 60,
                "total_amount": 15000.0,
            },
            {
                "transaction_type": "TRANSFER",
                "transaction_count": 40,
                "total_amount": 10000.0,
            },
        ],
        "transaction_trend": [
            {
                "step": 1,
                "transactions": 10,
                "total_amount": 2500.0,
            }
        ],
    }

    monkeypatch.setattr(
        dashboard,
        "get_dashboard_analytics",
        lambda: expected_data,
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/dashboard/analytics")

    assert response.status_code == 200
    assert response.json() == expected_data


def test_dashboard_analytics_internal_error(monkeypatch):
    def raise_error():
        raise RuntimeError("Database unavailable")

    monkeypatch.setattr(
        dashboard,
        "get_dashboard_analytics",
        raise_error,
    )

    with TestClient(app) as client:
        response = client.get("/api/v1/dashboard/analytics")

    assert response.status_code == 500
    assert response.json() == {
        "detail": "Unable to retrieve dashboard analytics."
    }