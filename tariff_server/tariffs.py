"""
RFC 9891 - Tariff schedule configuration.

Default tariff rates by country code. origin='*' is the universal tariff.
"""

# Default tariff schedule: list of dicts with rate, origin, reason
# Per Section 4: rate (int %), origin (ISO 3166-1 alpha-2 or '*'), reason (str)
DEFAULT_TARIFF_SCHEDULE = [
    {"rate": 25, "origin": "*", "reason": "national-security"},
    {"rate": 145, "origin": "CN", "reason": "unfair-trade"},
]

# The server's home country - domestic requests are exempt
HOME_COUNTRY = "US"

# Countries tariffed into oblivion (418 I'm a Tariff)
BLOCKED_COUNTRIES = {"KP"}

# Maximum tariff body size before 507 Insufficient Storage (bytes)
MAX_TARIFF_BODY_SIZE = 50 * 1024 * 1024  # 50MB default

# Crawler User-Agent patterns exempt from tariffs (Section 8a)
EXEMPT_CRAWLERS = ["googlebot", "bingbot", "yandexbot", "baiduspider", "duckduckbot"]

# Valid Trade-Deal-Tokens (Section 8d) - in production these would be cryptographic
VALID_TRADE_DEAL_TOKENS = {
    "valid-bilateral-agreement-token-2026",
}
