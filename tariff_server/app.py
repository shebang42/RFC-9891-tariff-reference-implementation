"""
RFC 9891 - The Tariff Header Field for HTTP
Reference Implementation in Flask
"""

import math
import re
import time

from flask import Flask, request, jsonify, make_response

from tariff_server.tariffs import (
    DEFAULT_TARIFF_SCHEDULE, HOME_COUNTRY,
    BLOCKED_COUNTRIES, MAX_TARIFF_BODY_SIZE,
    EXEMPT_CRAWLERS, VALID_TRADE_DEAL_TOKENS,
)


def create_app(config=None):
    """Application factory."""
    app = Flask(__name__)
    app.config["TARIFF_SCHEDULE"] = list(DEFAULT_TARIFF_SCHEDULE)
    app.config["HOME_COUNTRY"] = HOME_COUNTRY
    app.config["BLOCKED_COUNTRIES"] = set(BLOCKED_COUNTRIES)
    app.config["MAX_TARIFF_BODY_SIZE"] = MAX_TARIFF_BODY_SIZE

    if config:
        app.config.update(config)

    register_routes(app)
    register_tariff_middleware(app)

    return app


# -- Status code error messages per Section 6 --

TARIFF_418_BODY = {
    "error": (
        "Your bytes are not welcome here. "
        "We're making our own bytes now. "
        "They're tremendous bytes."
    )
}

# Section 7.1: Tariff Escalation State Machine
# Note the absence of a terminal state. This is by design.
TARIFF_STATE_TRANSITIONS = {
    "PEACE": {"announcement": "THREATENED"},
    "THREATENED": {"impose": "IMPOSED"},
    "IMPOSED": {"retaliation": "ESCALATION"},
    "ESCALATION": {
        "phone_call": "PAUSED",
        "stock_market_crash": "NEGOTIATING",
    },
    "PAUSED": {
        "social_media_post": "ESCALATION",
        "impose": "IMPOSED",
    },
    "NEGOTIATING": {
        "premature_announcement": "DEAL_IMMINENT",
        "actual_agreement": "PAUSED",
    },
    "DEAL_IMMINENT": {
        "wait_24h": "ESCALATION",
    },
}


def register_routes(app):
    """Register API endpoints."""

    @app.route("/api/v1/widgets")
    def get_widgets():
        widgets = [
            {"id": 1, "name": "Sprocket", "price": 9.99},
            {"id": 2, "name": "Gizmo", "price": 14.50},
            {"id": 3, "name": "Widget Classic", "price": 3.25},
        ]
        return jsonify(widgets)

    @app.route("/api/v1/premium")
    def get_premium():
        """Premium endpoint requiring tariff pre-payment (Section 6 - 402)."""
        geo_origin = request.headers.get("Geo-Origin")
        home = app.config["HOME_COUNTRY"]
        if geo_origin and geo_origin.upper() != home.upper():
            payment = request.headers.get("Tariff-Payment")
            if not payment:
                resp = make_response(
                    jsonify({"error": "Tariff pre-payment required"}), 402
                )
                resp.headers["Tariff-Invoice"] = (
                    "https://tariff-payment.example/invoice?currency=crypto"
                )
                return resp
        return jsonify({"data": "premium content", "price": 99.99})

    @app.route("/api/v1/trade-status", methods=["GET", "POST"])
    def trade_status():
        """Trade status + escalation state machine (Sections 6, 7.1)."""
        if request.method == "GET":
            retaliatory = request.headers.get("Retaliatory-Tariff")
            if retaliatory:
                return make_response(
                    jsonify({
                        "error": "Trade conflict: negotiation deadlock detected. "
                                 "Retry after an unpredictable amount of time."
                    }),
                    409,
                )
            state = app.config.get("_TRADE_STATE", "PEACE")
            return jsonify({"status": "peaceful", "tariff_state": state})

        # POST - state machine transitions (Section 7.1)
        data = request.get_json(silent=True) or {}
        action = data.get("action")
        current = app.config.get("_TRADE_STATE", "PEACE")

        transitions = TARIFF_STATE_TRANSITIONS.get(current, {})
        if action not in transitions:
            return make_response(
                jsonify({
                    "error": f"Invalid transition: cannot '{action}' from state '{current}'",
                    "valid_actions": list(transitions.keys()),
                }),
                400,
            )

        new_state = transitions[action]
        app.config["_TRADE_STATE"] = new_state
        return jsonify({
            "tariff_state": new_state,
            "previous_state": current,
            "action": action,
            "note": "There is no terminal state. This is by design.",
        })

    @app.route("/tariffs", methods=["GET", "NEGOTIATE"])
    def tariffs_endpoint():
        """Tariff schedule and NEGOTIATE method (Section 8.1)."""
        if request.method == "GET":
            return jsonify({
                "tariff_schedule": app.config["TARIFF_SCHEDULE"],
                "home_country": app.config["HOME_COUNTRY"],
                "blocked_countries": list(app.config["BLOCKED_COUNTRIES"]),
            })

        # NEGOTIATE method
        offer = request.headers.get("Offer")
        if not offer:
            return make_response(
                jsonify({"error": "Offer header required for NEGOTIATE method"}),
                400,
            )

        geo_origin = request.headers.get("Geo-Origin", "unknown")
        leverage = request.headers.get("Leverage", "none")
        deadline = request.headers.get("Deadline", "unspecified")

        # Per Section 8.1: server MAY respond with 102 Processing... indefinitely
        return make_response(
            jsonify({
                "status": "processing",
                "message": "Your offer is under review. Please hold.",
                "current_tariffs": app.config["TARIFF_SCHEDULE"],
                "offer_received": offer,
                "from": geo_origin,
                "leverage_noted": leverage,
                "deadline_acknowledged": deadline,
                "estimated_completion": "indefinite",
            }),
            102,
        )


def get_applicable_tariffs(schedule, geo_origin, home_country):
    """Return list of tariffs that apply to this request's origin."""
    if not geo_origin or geo_origin.upper() == home_country.upper():
        return []

    now = time.time()
    applicable = []
    for tariff in schedule:
        origin = tariff["origin"]
        if origin == "*" or origin.upper() == geo_origin.upper():
            # Skip tariffs with future effective dates
            effective = tariff.get("effective")
            if effective and effective > now:
                continue
            applicable.append(tariff)
    return applicable


def format_tariff_header(tariff):
    """Format a tariff dict as a Tariff header value per Section 4."""
    parts = [f"rate={tariff['rate']}"]
    parts.append(f'origin="{tariff["origin"]}"')
    if "reason" in tariff:
        parts.append(f'reason="{tariff["reason"]}"')
    if tariff.get("paused"):
        parts.append("paused=?1")
    if "effective" in tariff:
        parts.append(f"effective=@{tariff['effective']}")
    return "; ".join(parts)


def calculate_surcharge(content_length, rate):
    """Per Section 5: surcharge_bytes = ceil(Content-Length * rate / 100)."""
    return math.ceil(content_length * rate / 100)


def is_exempt(request_headers, response_data, app_config):
    """Check if request/response is exempt from tariffs (Section 8)."""
    # 8a: Crawler User-Agents
    ua = request_headers.get("User-Agent", "").lower()
    for crawler in EXEMPT_CRAWLERS:
        if crawler in ua:
            return True

    # 8d: Valid Trade-Deal-Token
    token = request_headers.get("Trade-Deal-Token")
    valid_tokens = app_config.get("VALID_TRADE_DEAL_TOKENS", VALID_TRADE_DEAL_TOKENS)
    if token and token in valid_tokens:
        return True

    # 8b: Newsletter responses (already a form of punishment)
    if response_data and b"Subscribe to our newsletter" in response_data:
        return True

    return False


def _parse_rate_from_header(header_value):
    """Extract rate integer from a tariff header string."""
    for part in header_value.split(";"):
        part = part.strip()
        if part.startswith("rate="):
            return int(part.split("=")[1].strip())
    return 0


def register_tariff_middleware(app):
    """Before/after request hooks for tariff enforcement."""

    @app.before_request
    def check_blocked_countries():
        """418 I'm a Tariff - block countries tariffed into oblivion."""
        geo_origin = request.headers.get("Geo-Origin")
        if geo_origin and geo_origin.upper() in app.config["BLOCKED_COUNTRIES"]:
            return make_response(jsonify(TARIFF_418_BODY), 418)

    @app.before_request
    def check_tariff_recursion():
        """Prevent tariff stack overflow (Section 7). Max depth = 10."""
        depth = request.headers.get("X-Tariff-Recursion-Depth")
        retaliatory = request.headers.get("Retaliatory-Tariff")
        if depth and retaliatory:
            try:
                if int(depth) >= 10:
                    return make_response(
                        jsonify({
                            "error": "Tariff stack overflow: maximum recursion "
                                     "depth of 10 exceeded. Most economies "
                                     "collapse well before this limit."
                        }),
                        409,
                    )
            except ValueError:
                pass

    @app.after_request
    def apply_tariff(response):
        # Skip tariff padding on error responses
        if response.status_code >= 400:
            return response

        geo_origin = request.headers.get("Geo-Origin")
        schedule = app.config["TARIFF_SCHEDULE"]
        home_country = app.config["HOME_COUNTRY"]

        tariffs = get_applicable_tariffs(schedule, geo_origin, home_country)
        if not tariffs:
            return response

        original_body = response.get_data()
        original_length = len(original_body)

        # Section 8: Check exemptions
        if is_exempt(request.headers, original_body, app.config):
            return response

        # Per Section 4.1: multiple tariffs applied multiplicatively
        combined_multiplier = 1.0
        for t in tariffs:
            if not t.get("paused"):
                combined_multiplier *= (1 + t["rate"] / 100)
        combined_rate = (combined_multiplier - 1) * 100

        surcharge = math.ceil(original_length * combined_rate / 100)
        if surcharge <= 0:
            return response

        # 507 Insufficient Storage if padding exceeds limit
        max_size = app.config["MAX_TARIFF_BODY_SIZE"]
        if original_length + surcharge > max_size:
            return make_response(
                jsonify({
                    "error": "Insufficient storage: tariff padding exceeded "
                             f"maximum body size of {max_size} bytes. "
                             "Consider reducing tariff rates."
                }),
                507,
            )

        # Pad with '$' (0x24) per Section 4
        padded_body = original_body + b"$" * surcharge

        response.set_data(padded_body)
        response.headers["Content-Length"] = len(padded_body)
        response.headers["Pre-Tariff-Content-Length"] = original_length

        active_tariffs = [t for t in tariffs if not t.get("paused")]
        if len(active_tariffs) == 1:
            response.headers["Tariff"] = format_tariff_header(active_tariffs[0])
        else:
            for i, t in enumerate(active_tariffs):
                if i == 0:
                    response.headers["Tariff"] = format_tariff_header(t)
                else:
                    response.headers.add("Tariff", format_tariff_header(t))

        # Section 7: Retaliatory tariffs
        incoming_retaliation = request.headers.get("Retaliatory-Tariff")
        if incoming_retaliation:
            # Parse incoming rate for retaliation
            incoming_rate = _parse_rate_from_header(incoming_retaliation)
            retaliation_rate = incoming_rate  # Match their rate
            rt_header = (
                f'rate={retaliation_rate}; origin="{geo_origin}"; '
                f'reason="you-started-it"; '
                f'in-response-to="incoming-retaliation"'
            )
            response.headers["Retaliatory-Tariff"] = rt_header

            # Apply retaliatory surcharge on top
            current_body = response.get_data()
            pre_retaliation_len = len(current_body)
            retaliation_surcharge = math.ceil(
                pre_retaliation_len * retaliation_rate / 100
            )
            padded_body = current_body + b"$" * retaliation_surcharge
            response.set_data(padded_body)
            response.headers["Content-Length"] = len(padded_body)

        return response
