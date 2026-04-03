"""
Feature 5: Retaliatory Tariffs (Section 7).

When a request includes a Retaliatory-Tariff header targeting the server's
country, the server MAY impose additional retaliatory tariffs.
Maximum recursion depth is 10 to prevent tariff stack overflow.
"""

import json


def test_retaliatory_tariff_applied(client):
    """Server adds Retaliatory-Tariff header when client retaliates."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Retaliatory-Tariff": 'rate=50; origin="US"; reason="you-started-it"',
    })
    assert resp.status_code == 200
    assert "Retaliatory-Tariff" in resp.headers


def test_retaliatory_tariff_increases_padding(client):
    """Retaliatory tariff adds even more padding to response."""
    # Normal CN request
    normal = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    normal_len = int(normal.headers["Content-Length"])

    # CN request with retaliation
    retaliatory = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Retaliatory-Tariff": 'rate=50; origin="US"; reason="you-started-it"',
    })
    retaliatory_len = int(retaliatory.headers["Content-Length"])

    assert retaliatory_len > normal_len


def test_retaliatory_tariff_includes_in_response_to(client):
    """Retaliatory-Tariff header includes in-response-to field."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Retaliatory-Tariff": 'rate=50; origin="US"; reason="you-started-it"',
    })
    rt_header = resp.headers["Retaliatory-Tariff"]
    assert "in-response-to=" in rt_header


def test_retaliatory_max_recursion_depth(client):
    """Max recursion depth of 10 prevents tariff stack overflow (Section 7)."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Retaliatory-Tariff": 'rate=50; origin="US"; reason="you-started-it"',
        "X-Tariff-Recursion-Depth": "10",
    })
    # At max depth, should get 409 Trade Conflict
    assert resp.status_code == 409
    data = json.loads(resp.get_data(as_text=True))
    assert "stack overflow" in data["error"].lower() or "recursion" in data["error"].lower()
