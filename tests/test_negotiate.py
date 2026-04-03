"""
Feature 7: NEGOTIATE Method (Section 8.1).

NEGOTIATE /tariffs allows clients to attempt tariff reduction.
Server MAY respond with 102 Processing... indefinitely.
"""

import json


def test_negotiate_returns_102(client):
    """NEGOTIATE method returns 102 Processing (Section 8.1)."""
    resp = client.open("/tariffs", method="NEGOTIATE", headers={
        "Geo-Origin": "CN",
        "Offer": 'rate=10; origin="*"',
        "Leverage": "we-have-rare-earth-minerals",
        "Deadline": "we-mean-it-this-time",
    })
    assert resp.status_code == 102


def test_negotiate_without_offer(client):
    """NEGOTIATE without Offer header returns 400."""
    resp = client.open("/tariffs", method="NEGOTIATE", headers={
        "Geo-Origin": "CN",
    })
    assert resp.status_code == 400
    data = json.loads(resp.get_data(as_text=True))
    assert "offer" in data["error"].lower()


def test_negotiate_with_favorable_offer(client):
    """A very favorable offer MAY result in a trade deal token."""
    resp = client.open("/tariffs", method="NEGOTIATE", headers={
        "Geo-Origin": "CN",
        "Offer": 'rate=0; origin="*"',
        "Leverage": "we-have-rare-earth-minerals",
        "Deadline": "we-mean-it-this-time",
    })
    # Even favorable offers get 102 - negotiations take forever
    assert resp.status_code == 102


def test_negotiate_returns_current_schedule(client):
    """GET /tariffs after NEGOTIATE still shows schedule."""
    # First NEGOTIATE (returns 102 with no body per HTTP semantics)
    resp = client.open("/tariffs", method="NEGOTIATE", headers={
        "Geo-Origin": "CN",
        "Offer": 'rate=10; origin="*"',
    })
    assert resp.status_code == 102

    # GET to see what was offered
    resp2 = client.get("/tariffs")
    data = json.loads(resp2.get_data(as_text=True))
    assert "tariff_schedule" in data


def test_get_tariffs_shows_schedule(client):
    """GET /tariffs returns current tariff schedule."""
    resp = client.get("/tariffs")
    assert resp.status_code == 200
    data = json.loads(resp.get_data(as_text=True))
    assert "tariff_schedule" in data
    assert len(data["tariff_schedule"]) >= 2
