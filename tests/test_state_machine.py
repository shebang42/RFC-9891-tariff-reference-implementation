"""
Feature 8: Tariff Escalation State Machine (Section 7.1).

States: PEACE -> THREATENED -> IMPOSED -> ESCALATION -> PAUSED -> NEGOTIATING
        -> DEAL_IMMINENT -> (back to ESCALATION, no terminal state)

Also tests paused tariffs and effective dates.
"""

import json
import time


def test_initial_state_is_peace(client):
    """Default trade state is PEACE."""
    resp = client.get("/api/v1/trade-status")
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "PEACE"


def test_announcement_transitions_to_threatened(client):
    """POST announcement transitions PEACE -> THREATENED."""
    resp = client.post("/api/v1/trade-status", json={
        "action": "announcement",
        "target": "CN",
        "message": "Tariffs are coming, believe me",
    })
    assert resp.status_code == 200
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "THREATENED"


def test_impose_transitions_to_imposed(client):
    """Transition from THREATENED -> IMPOSED."""
    # First go to THREATENED
    client.post("/api/v1/trade-status", json={
        "action": "announcement", "target": "CN",
    })
    # Then impose
    resp = client.post("/api/v1/trade-status", json={
        "action": "impose", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "IMPOSED"


def test_retaliation_transitions_to_escalation(client):
    """IMPOSED -> ESCALATION on retaliation."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "retaliation", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "ESCALATION"


def test_phone_call_pauses_escalation(client):
    """ESCALATION -> PAUSED on phone_call."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "retaliation", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "phone_call", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "PAUSED"


def test_social_media_post_re_escalates(client):
    """PAUSED -> ESCALATION on social_media_post."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "retaliation", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "phone_call", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "social_media_post", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "ESCALATION"


def test_stock_market_crash_starts_negotiating(client):
    """ESCALATION -> NEGOTIATING on stock_market_crash."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "retaliation", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "stock_market_crash", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "NEGOTIATING"


def test_premature_announcement_goes_to_deal_imminent(client):
    """NEGOTIATING -> DEAL_IMMINENT on premature_announcement."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "retaliation", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "stock_market_crash", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "premature_announcement", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "DEAL_IMMINENT"


def test_deal_imminent_returns_to_escalation(client):
    """DEAL_IMMINENT -> ESCALATION (no terminal state!)."""
    client.post("/api/v1/trade-status", json={"action": "announcement", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "impose", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "retaliation", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "stock_market_crash", "target": "CN"})
    client.post("/api/v1/trade-status", json={"action": "premature_announcement", "target": "CN"})
    resp = client.post("/api/v1/trade-status", json={
        "action": "wait_24h", "target": "CN",
    })
    data = json.loads(resp.get_data(as_text=True))
    assert data["tariff_state"] == "ESCALATION"


def test_invalid_transition(client):
    """Invalid action from current state returns error."""
    resp = client.post("/api/v1/trade-status", json={
        "action": "phone_call", "target": "CN",  # Can't phone_call from PEACE
    })
    assert resp.status_code == 400


def test_paused_tariff_not_applied(app, client):
    """Tariffs with paused=true are not applied (Section 4)."""
    app.config["TARIFF_SCHEDULE"] = [
        {"rate": 25, "origin": "*", "reason": "national-security", "paused": True},
    ]
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    assert "Pre-Tariff-Content-Length" not in resp.headers
    assert "$" not in resp.get_data(as_text=True)


def test_effective_date_future_not_applied(app, client):
    """Tariffs with future effective date are not applied yet."""
    future_ts = int(time.time()) + 86400 * 90  # 90 days from now
    app.config["TARIFF_SCHEDULE"] = [
        {"rate": 25, "origin": "*", "reason": "vibes", "effective": future_ts},
    ]
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    assert "Pre-Tariff-Content-Length" not in resp.headers


def test_effective_date_past_is_applied(app, client):
    """Tariffs with past effective date are applied."""
    past_ts = int(time.time()) - 86400  # yesterday
    app.config["TARIFF_SCHEDULE"] = [
        {"rate": 25, "origin": "*", "reason": "tuesday", "effective": past_ts},
    ]
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    assert "Tariff" in resp.headers
