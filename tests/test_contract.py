import pytest
from fastapi.testclient import TestClient

from app.exceptions import swallow
from app.main import create_app


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("SPLITBILL_DB", raising=False)
    monkeypatch.setenv("DB_PATH", str(tmp_path / "splitbill.db"))
    with TestClient(create_app()) as test_client:
        yield test_client


def create_group(client, participants):
    response = client.post("/groups", json={"name": "O'Brien's dinner", "participants": participants})
    assert response.status_code == 201
    return f"/groups/{response.json()['id']}"


@pytest.mark.parametrize(
    ("participants", "expected"),
    [
        (["O'Brien", "Rhea", "Asha"], {"O'Brien": "34.00", "Rhea": "33.00"}),
        (["Asha", "O'Brien", "Rhea"], {"O'Brien": "33.00", "Rhea": "33.00"}),
    ],
)
def test_settlement_uses_group_order(client, monkeypatch, participants, expected):
    monkeypatch.setenv("SPLITBILL_CURRENCY", "INR")
    group = create_group(client, participants)
    assert client.get(group).json()["participants"] == participants
    response = client.post(
        f"{group}/expenses",
        json={"payer": "Asha", "amount": "100.00", "description": "O'Brien's dinner"},
    )
    assert response.status_code == 201
    assert response.json()["participants"] == participants
    transfers = client.get(f"{group}/settlement").json()["transfers"]
    assert {item["from"]: item["amount"] for item in transfers} == expected
    assert {item["to"] for item in transfers} == {"Asha"}
    assert "INR" in client.get(f"{group}/summary").json()["summary"]


@pytest.mark.parametrize(
    "changes",
    [
        {"amount": "10.999"},
        {"amount": "0.00"},
        {"payer": "Unknown"},
        {"participants": []},
        {"participants": ["Unknown"]},
        {"participants": ["Asha", "Asha"]},
        {"description": 12},
    ],
)
def test_invalid_expense(client, changes):
    group = create_group(client, ["Asha", "Dev"])
    payload = {"payer": "Asha", "amount": "10.00", **changes}
    assert client.post(f"{group}/expenses", json=payload).status_code in (400, 422)
    assert client.get(f"{group}/settlement").json() == {"transfers": []}


@pytest.mark.parametrize(
    ("name", "participants"),
    [(" ", ["Asha"]), ("Dinner", [" "]), ("Dinner", []), ("Dinner", ["Asha", "Asha"])],
)
def test_invalid_group(client, name, participants):
    response = client.post("/groups", json={"name": name, "participants": participants})
    assert response.status_code in (400, 422)


def test_missing_group(client):
    group = "/groups/500"
    for path in (group, f"{group}/settlement", f"{group}/summary"):
        assert client.get(path).status_code == 404
    assert client.post(f"{group}/expenses", json={}).status_code == 404


def test_paying_only_for_yourself(client):
    group = create_group(client, ["Asha", "Dev"])
    payload = {"payer": "Asha", "amount": "10.99", "participants": ["Asha"]}
    assert client.post(f"{group}/expenses", json=payload).status_code == 201
    assert client.get(f"{group}/settlement").json() == {"transfers": []}
    assert client.get(f"{group}/summary").json()["summary"].endswith("is settled")


def test_unexpected_error_returns_500():
    @swallow
    def fail():
        raise RuntimeError("unexpected")

    assert fail().status_code == 500


def test_fractional_remainder_keeps_full_amount(client):
    group = create_group(client, ["Asha", "Dev", "Rhea"])
    payload = {
        "payer": "Asha",
        "amount": "100.25",
        "participants": ["Dev", "Rhea"],
    }
    assert client.post(f"{group}/expenses", json=payload).status_code == 201
    transfers = client.get(f"{group}/settlement").json()["transfers"]
    assert {item["from"]: item["amount"] for item in transfers} == {
        "Dev": "50.25",
        "Rhea": "50.00",
    }
