"""
Feature 4: New Status Codes (Section 6).

418 I'm a Tariff - country tariffed into oblivion
402 Payment Required - insufficient tariff pre-payment
409 Trade Conflict - reciprocal tariff deadlock
507 Insufficient Storage - tariff padding exceeds storage
"""

import json


def test_418_tariffed_into_oblivion(client):
    """418 when country is on the blocked list (Section 6)."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "KP"})
    assert resp.status_code == 418
    data = json.loads(resp.get_data(as_text=True))
    assert "error" in data
    assert "bytes are not welcome here" in data["error"]


def test_418_response_body(client):
    """418 SHOULD include the specified error message."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "KP"})
    data = json.loads(resp.get_data(as_text=True))
    assert "tremendous bytes" in data["error"]


def test_402_without_tariff_payment(client):
    """402 when Tariff-Payment header is required but missing."""
    resp = client.get("/api/v1/premium", headers={"Geo-Origin": "CN"})
    assert resp.status_code == 402
    assert "Tariff-Invoice" in resp.headers


def test_409_trade_conflict(client):
    """409 Trade Conflict endpoint for deadlocked negotiations."""
    resp = client.get("/api/v1/trade-status", headers={
        "Geo-Origin": "CN",
        "Retaliatory-Tariff": 'rate=50; origin="US"; reason="you-started-it"'
    })
    assert resp.status_code == 409
    data = json.loads(resp.get_data(as_text=True))
    assert "deadlock" in data["error"].lower() or "conflict" in data["error"].lower()


def test_507_excessive_tariff_rate(app, client):
    """507 when tariff rate is so high padding exceeds storage limit."""
    # Configure an absurd tariff rate
    app.config["TARIFF_SCHEDULE"] = [
        {"rate": 9999, "origin": "*", "reason": "why-not"},
    ]
    app.config["MAX_TARIFF_BODY_SIZE"] = 1024  # 1KB limit
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    assert resp.status_code == 507
    data = json.loads(resp.get_data(as_text=True))
    assert "storage" in data["error"].lower() or "exceeded" in data["error"].lower()
