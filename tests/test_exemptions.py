"""
Feature 6: Exemptions (Section 8).

a) Googlebot and similar crawlers - exempt
b) Responses containing "Subscribe to our newsletter" - already punishment
c) DNS queries - N/A for HTTP
d) Trade-Deal-Token header - bilateral agreement
"""


def test_googlebot_exempt(client):
    """Googlebot User-Agent is exempt from tariffs (Section 8a)."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "User-Agent": "Mozilla/5.0 (compatible; Googlebot/2.1)",
    })
    assert resp.status_code == 200
    assert "Tariff" not in resp.headers
    assert "$" not in resp.get_data(as_text=True)


def test_bingbot_exempt(client):
    """Other crawlers like Bingbot are also exempt."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "User-Agent": "Mozilla/5.0 (compatible; bingbot/2.0)",
    })
    assert "Tariff" not in resp.headers


def test_trade_deal_token_exempt(client):
    """Valid Trade-Deal-Token exempts from tariffs (Section 8d)."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Trade-Deal-Token": "valid-bilateral-agreement-token-2026",
    })
    assert resp.status_code == 200
    assert "Tariff" not in resp.headers


def test_invalid_trade_deal_token_not_exempt(client):
    """Invalid/expired Trade-Deal-Token does NOT exempt."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "Trade-Deal-Token": "expired-token",
    })
    assert "Tariff" in resp.headers


def test_newsletter_response_exempt(app, client):
    """Responses containing 'Subscribe to our newsletter' are exempt (Section 8b)."""
    # Register a route that returns newsletter content
    @app.route("/newsletter")
    def newsletter():
        return "<html><body>Subscribe to our newsletter for updates!</body></html>"

    resp = client.get("/newsletter", headers={"Geo-Origin": "CN"})
    assert resp.status_code == 200
    assert "Tariff" not in resp.headers


def test_normal_user_agent_not_exempt(client):
    """Normal browsers are not exempt from tariffs."""
    resp = client.get("/api/v1/widgets", headers={
        "Geo-Origin": "CN",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)",
    })
    assert "Tariff" in resp.headers
