"""
Feature 3: Tariff Stacking (Section 4.1).

Multiple tariffs applied multiplicatively, not additively.
Example: 25% + 145% = (1.25 * 2.45 - 1) * 100 = 206.25%
"""

import math


def test_stacked_tariffs_multiplicative(client):
    """CN gets both universal 25% and CN-specific 145%, multiplicatively."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    pre_tariff_len = int(resp.headers["Pre-Tariff-Content-Length"])
    total_len = int(resp.headers["Content-Length"])

    # (1.25 * 2.45 - 1) * 100 = 206.25%
    expected_surcharge = math.ceil(pre_tariff_len * 206.25 / 100)
    assert total_len == pre_tariff_len + expected_surcharge


def test_multiple_tariff_headers(client):
    """Multiple Tariff headers MUST appear when multiple tariffs apply."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    tariff_headers = resp.headers.getlist("Tariff")
    assert len(tariff_headers) == 2


def test_single_tariff_no_stacking(client):
    """A country with only universal tariff gets simple rate."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "GB"})
    pre_tariff_len = int(resp.headers["Pre-Tariff-Content-Length"])
    total_len = int(resp.headers["Content-Length"])

    expected_surcharge = math.ceil(pre_tariff_len * 25 / 100)
    assert total_len == pre_tariff_len + expected_surcharge


def test_padding_exceeds_content(client):
    """Section 4.1: padding may exceed original content. This is working as intended."""
    resp = client.get("/api/v1/widgets", headers={"Geo-Origin": "CN"})
    pre_tariff_len = int(resp.headers["Pre-Tariff-Content-Length"])
    total_len = int(resp.headers["Content-Length"])
    surcharge = total_len - pre_tariff_len
    # 206.25% means surcharge > 2x original content
    assert surcharge > pre_tariff_len
