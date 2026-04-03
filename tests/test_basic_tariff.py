"""
Feature 1: Basic tariff application.

RFC 9891 Section 4-5:
- Tariff header with rate, origin, reason
- Surcharge = ceil(Content-Length * rate / 100) bytes of '$' padding
- Pre-Tariff-Content-Length header preserves original size
- Content-Length updated to include padding
"""

import json
import math


def test_no_tariff_without_geo_origin(client):
    """Requests without Geo-Origin get no tariff applied."""
    resp = client.get("/api/v1/widgets")
    assert resp.status_code == 200
    assert "Tariff" not in resp.headers
    assert "$" not in resp.get_data(as_text=True)


def test_domestic_request_no_tariff(client):
    """Requests from the server's own country get no tariff."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "US"})
    assert resp.status_code == 200
    assert "Tariff" not in resp.headers


def test_tariff_applied_to_foreign_request(client):
    """Foreign requests get tariff padding applied."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    assert resp.status_code == 200
    assert "Tariff" in resp.headers


def test_tariff_padding_is_dollar_signs(client):
    """Padding bytes MUST be '$' (0x24) per RFC 9891 Section 4."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    body = resp.get_data(as_text=True)
    # Body should end with dollar signs
    assert body.endswith("$")


def test_tariff_surcharge_calculation(client):
    """surcharge_bytes = ceil(Content-Length * rate / 100) per Section 5.

    DE gets only the universal 25% tariff (single tariff, no stacking).
    """
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    pre_tariff_len = int(resp.headers["Pre-Tariff-Content-Length"])
    rate = _extract_rate(resp.headers["Tariff"])
    assert rate == 25
    expected_surcharge = math.ceil(pre_tariff_len * rate / 100)
    actual_total = int(resp.headers["Content-Length"])
    assert actual_total == pre_tariff_len + expected_surcharge


def test_pre_tariff_content_length_header(client):
    """Pre-Tariff-Content-Length MUST be present when tariff applied (Section 5)."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    assert "Pre-Tariff-Content-Length" in resp.headers
    pre_len = int(resp.headers["Pre-Tariff-Content-Length"])
    # Pre-tariff length should match just the JSON content
    body = resp.get_data(as_text=True)
    json_part = body.rstrip("$")
    assert pre_len == len(json_part.encode("utf-8"))


def test_tariff_header_format(client):
    """Tariff header includes rate, origin, reason per Section 4."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    tariff = resp.headers["Tariff"]
    assert "rate=" in tariff
    assert "origin=" in tariff
    assert "reason=" in tariff


def test_universal_tariff(client):
    """origin='*' applies to all foreign requests (Section 4)."""
    # Any non-domestic country should get tariffed
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "DE"})
    assert resp.status_code == 200
    assert "Tariff" in resp.headers


def _extract_rate(tariff_header):
    """Parse rate from Tariff header string."""
    for part in tariff_header.split(";"):
        part = part.strip()
        if part.startswith("rate="):
            return int(part.split("=")[1].strip())
    raise ValueError(f"No rate found in: {tariff_header}")
