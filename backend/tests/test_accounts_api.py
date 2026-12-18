
import sys
from pathlib import Path

from fastapi.testclient import TestClient

# Add backend directory to Python import path.
BACKEND_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND_DIR))

from app.main import app

client = TestClient(app)

TEST_ACCOUNT = "C1000000639"
TRACE_ACCOUNT = "C1636588948"


def test_account_summary():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}"
    )

    assert response.status_code == 200

    data = response.json()

    assert data["total_transactions"] == 1
    assert data["outgoing_count"] == 1
    assert data["incoming_count"] == 0


def test_outgoing_transactions():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={"direction": "outgoing", "limit": 10},
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["transaction_id"] == 3196943


def test_incoming_transactions():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={"direction": "incoming", "limit": 10},
    )

    assert response.status_code == 200
    assert response.json() == []


def test_account_connections():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/connections"
    )

    assert response.status_code == 200

    data = response.json()

    assert len(data) == 1
    assert data[0]["counterparty_id"] == "C785826240"


def test_unknown_account():
    response = client.get(
        "/api/v1/accounts/UNKNOWN_ACCOUNT_123"
    )

    assert response.status_code == 404


def test_invalid_transaction_direction():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={"direction": "invalid"},
    )

    assert response.status_code == 422


def test_transaction_type_filter():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={
            "direction": "outgoing",
            "transaction_type": "CASH_OUT",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["transaction_type"] == "CASH_OUT"


def test_transaction_step_range():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={
            "direction": "outgoing",
            "start_step": 200,
            "end_step": 300,
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["step"] == 249


def test_transaction_outside_step_range():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={
            "direction": "outgoing",
            "start_step": 300,
            "end_step": 400,
        },
    )

    assert response.status_code == 200
    assert response.json() == []


def test_transaction_pagination():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={
            "direction": "outgoing",
            "limit": 1,
            "offset": 1,
        },
    )

    assert response.status_code == 200
    assert response.json() == []


def test_invalid_step_range():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/transactions",
        params={
            "direction": "outgoing",
            "start_step": 300,
            "end_step": 200,
        },
    )

    assert response.status_code == 422


# ==========================================
# TWO-HOP RELATIONSHIP TRACING TESTS
# ==========================================

def test_successful_two_hop_trace():
    response = client.get(
        f"/api/v1/accounts/{TRACE_ACCOUNT}/trace",
        params={"limit": 20},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source_account"] == TRACE_ACCOUNT
    assert data["paths_found"] >= 1

    path = data["paths"][0]

    assert path["first_transaction_id"] == 560
    assert path["source_account"] == TRACE_ACCOUNT
    assert path["bridge_account"] == "C2050019814"

    assert path["second_transaction_id"] == 1638218
    assert path["destination_account"] == "C773132573"

    assert path["first_step"] == 1
    assert path["second_step"] == 157

    assert path["first_transaction_type"] == "TRANSFER"
    assert path["second_transaction_type"] == "TRANSFER"


def test_two_hop_trace_with_no_paths():
    response = client.get(
        f"/api/v1/accounts/{TEST_ACCOUNT}/trace",
        params={"limit": 20},
    )

    assert response.status_code == 200

    data = response.json()

    assert data["source_account"] == TEST_ACCOUNT
    assert data["paths_found"] == 0
    assert data["paths"] == []


def test_unknown_account_trace():
    response = client.get(
        "/api/v1/accounts/UNKNOWN_ACCOUNT_123/trace"
    )

    assert response.status_code == 404


def test_invalid_trace_limit():
    response = client.get(
        f"/api/v1/accounts/{TRACE_ACCOUNT}/trace",
        params={"limit": 0},
    )

    assert response.status_code == 422
