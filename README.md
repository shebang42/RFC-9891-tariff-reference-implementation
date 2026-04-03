# RFC 9891 - HTTP Tariff Header Field: Reference Implementation

A Flask reference implementation of [RFC 9891](https://github.com/shebang42/RFC-9891/blob/main/RFC9891.txt) -
*The Tariff Header Field for the Hypertext Transfer Protocol*.

> This mechanism is intended to restore fairness to international data exchange
> by ensuring that no nation achieves an unfair surplus in its HTTP transaction balance.

## Quick Start

```bash
pip install -r requirements.txt
python run.py
```

The server starts on `http://localhost:8091`.

## Running Tests

```bash
python -m pytest tests/ -v
```

## Features Implemented

| RFC Section | Feature | Status |
|-------------|---------|--------|
| 4 | Tariff header field (rate, origin, reason, paused, effective) | Done |
| 4.1 | Tariff stacking (multiplicative) | Done |
| 5 | Surcharge calculation + `$` padding + `Pre-Tariff-Content-Length` | Done |
| 6 | Status codes: 418, 402, 409, 507 | Done |
| 7 | Retaliatory tariffs | Done |
| 7.1 | Tariff escalation state machine | Done |
| 8 | Exemptions (crawlers, newsletters, Trade-Deal-Token) | Done |
| 8.1 | NEGOTIATE method | Done |

## Curl Examples

### 1. Basic Request (No Tariff - Domestic)

```bash
curl -s http://localhost:8091/api/v1/widgets
```

**Expected Output:**
```json
[
  {"id": 1, "name": "Sprocket", "price": 9.99},
  {"id": 2, "name": "Gizmo", "price": 14.5},
  {"id": 3, "name": "Widget Classic", "price": 3.25}
]
```

### 2. Foreign Request (25% Universal Tariff)

```bash
curl -s -D- http://localhost:8091/api/v1/widgets -H "Geo-Origin: DE"
```

**Expected Output:**
```
HTTP/1.1 200 OK
Content-Type: application/json
Tariff: rate=25; origin="*"; reason="national-security"
Pre-Tariff-Content-Length: 125
Content-Length: 157

[{"id":1,"name":"Sprocket","price":9.99},{"id":2,"name":"Gizmo","price":14.5},{"id":3,"name":"Widget Classic","price":3.25}]
$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$$
```

### 3. Tariff Stacking (CN gets 25% universal + 145% country-specific = 206.25% combined)

```bash
curl -s -D- http://localhost:8091/api/v1/widgets -H "Geo-Origin: CN"
```

**Expected Output:**
```
HTTP/1.1 200 OK
Tariff: rate=25; origin="*"; reason="national-security"
Tariff: rate=145; origin="CN"; reason="unfair-trade"
Pre-Tariff-Content-Length: 125
Content-Length: 383

[{"id":1,...}]$$$$$$$$$$$$$$$$$$$$$$$$...(258 dollar signs)
```

Note: surcharge = ceil(125 * 206.25 / 100) = 258 bytes of `$` padding.

### 4. 418 I'm a Tariff (Blocked Country)

```bash
curl -s -D- http://localhost:8091/api/v1/widgets -H "Geo-Origin: KP"
```

**Expected Output:**
```
HTTP/1.1 418 UNKNOWN

{"error":"Your bytes are not welcome here. We're making our own bytes now. They're tremendous bytes."}
```

### 5. 402 Payment Required (Premium Endpoint)

```bash
curl -s -D- http://localhost:8091/api/v1/premium -H "Geo-Origin: CN"
```

**Expected Output:**
```
HTTP/1.1 402 PAYMENT REQUIRED
Tariff-Invoice: https://tariff-payment.example/invoice?currency=crypto

{"error":"Tariff pre-payment required"}
```

### 6. 409 Trade Conflict (Retaliatory Deadlock)

```bash
curl -s -D- http://localhost:8091/api/v1/trade-status \
  -H "Geo-Origin: CN" \
  -H 'Retaliatory-Tariff: rate=50; origin="US"; reason="you-started-it"'
```

**Expected Output:**
```
HTTP/1.1 409 CONFLICT

{"error":"Trade conflict: negotiation deadlock detected. Retry after an unpredictable amount of time."}
```

### 7. Retaliatory Tariff Response

```bash
curl -s -D- http://localhost:8091/api/v1/widgets \
  -H "Geo-Origin: CN" \
  -H 'Retaliatory-Tariff: rate=50; origin="US"; reason="you-started-it"'
```

**Expected Output:**
```
HTTP/1.1 200 OK
Tariff: rate=25; origin="*"; reason="national-security"
Tariff: rate=145; origin="CN"; reason="unfair-trade"
Retaliatory-Tariff: rate=50; origin="CN"; reason="you-started-it"; in-response-to="incoming-retaliation"
Pre-Tariff-Content-Length: 125
Content-Length: 575

[...original JSON...]$$$$...(258 tariff dollars)$$$$...(192 retaliatory dollars)
```

### 8. Googlebot Exemption

```bash
curl -s -D- http://localhost:8091/api/v1/widgets \
  -H "Geo-Origin: CN" \
  -H "User-Agent: Mozilla/5.0 (compatible; Googlebot/2.1)"
```

**Expected Output:**
```
HTTP/1.1 200 OK
Content-Type: application/json

[{"id":1,"name":"Sprocket","price":9.99},...] (no tariff padding!)
```

### 9. Trade Deal Token Exemption

```bash
curl -s -D- http://localhost:8091/api/v1/widgets \
  -H "Geo-Origin: CN" \
  -H "Trade-Deal-Token: valid-bilateral-agreement-token-2026"
```

**Expected Output:**
```
HTTP/1.1 200 OK
Content-Type: application/json

[{"id":1,...}] (no tariff padding - trade deal in effect)
```

### 10. View Tariff Schedule

```bash
curl -s http://localhost:8091/tariffs | python -m json.tool
```

**Expected Output:**
```json
{
  "tariff_schedule": [
    {"rate": 25, "origin": "*", "reason": "national-security"},
    {"rate": 145, "origin": "CN", "reason": "unfair-trade"}
  ],
  "home_country": "US",
  "blocked_countries": ["KP"]
}
```

### 11. NEGOTIATE Method

```bash
curl -s -D- -X NEGOTIATE http://localhost:8091/tariffs \
  -H "Geo-Origin: CN" \
  -H 'Offer: rate=10; origin="*"' \
  -H "Leverage: we-have-rare-earth-minerals" \
  -H "Deadline: we-mean-it-this-time"
```

**Expected Output:**
```
HTTP/1.1 102 PROCESSING
```

(The server MAY respond with 102 Processing... indefinitely.)

### 12. Tariff Escalation State Machine

```bash
# Check current state
curl -s http://localhost:8091/api/v1/trade-status
# {"status":"peaceful","tariff_state":"PEACE"}

# Announce tariffs
curl -s -X POST http://localhost:8091/api/v1/trade-status \
  -H "Content-Type: application/json" \
  -d '{"action":"announcement","target":"CN"}'
# {"tariff_state":"THREATENED",...}

# Impose tariffs
curl -s -X POST http://localhost:8091/api/v1/trade-status \
  -H "Content-Type: application/json" \
  -d '{"action":"impose","target":"CN"}'
# {"tariff_state":"IMPOSED",...}

# They retaliate
curl -s -X POST http://localhost:8091/api/v1/trade-status \
  -H "Content-Type: application/json" \
  -d '{"action":"retaliation","target":"CN"}'
# {"tariff_state":"ESCALATION",...}

# Someone makes a phone call
curl -s -X POST http://localhost:8091/api/v1/trade-status \
  -H "Content-Type: application/json" \
  -d '{"action":"phone_call","target":"CN"}'
# {"tariff_state":"PAUSED",...}

# Someone posts on social media
curl -s -X POST http://localhost:8091/api/v1/trade-status \
  -H "Content-Type: application/json" \
  -d '{"action":"social_media_post","target":"CN"}'
# {"tariff_state":"ESCALATION",...}
# (Note: there is no terminal state. This is by design.)
```

### 13. Tariff Stack Overflow Prevention

```bash
curl -s -D- http://localhost:8091/api/v1/widgets \
  -H "Geo-Origin: CN" \
  -H 'Retaliatory-Tariff: rate=50; origin="US"; reason="you-started-it"' \
  -H "X-Tariff-Recursion-Depth: 10"
```

**Expected Output:**
```
HTTP/1.1 409 CONFLICT

{"error":"Tariff stack overflow: maximum recursion depth of 10 exceeded. Most economies collapse well before this limit."}
```

## Tariff Escalation State Machine

RFC 9891 Section 7.1 defines a state machine governing the lifecycle of tariff
negotiations. The implementation faithfully reproduces the RFC's transition
graph:

```
PEACE --[announcement]--> THREATENED
THREATENED --[impose]--> IMPOSED
IMPOSED --[retaliation]--> ESCALATION
ESCALATION --[phone_call]--> PAUSED
ESCALATION --[stock_market_crash]--> NEGOTIATING
PAUSED --[social_media_post]--> ESCALATION
PAUSED --[impose]--> IMPOSED
NEGOTIATING --[premature_announcement]--> DEAL_IMMINENT
NEGOTIATING --[actual_agreement]--> PAUSED
DEAL_IMMINENT --[wait_24h]--> ESCALATION
```

### Why there is no terminal state

Implementers will note the absence of a terminal state. This is by design.

The RFC authors observe that real-world tariff negotiations never truly
conclude. A "deal" merely transitions to PAUSED, from which a single social
media post can reignite ESCALATION. A DEAL_IMMINENT always collapses back to
ESCALATION after 24 hours. Even NEGOTIATING, the closest thing to progress, is
one premature_announcement away from DEAL_IMMINENT, which is itself one
wait_24h away from ESCALATION.

The state machine is therefore a cycle with no absorbing state -- every path
eventually loops back through ESCALATION. This models the RFC's core insight
that tariff policy is not a problem to be solved but a condition to be endured.

In the implementation, we enforce this structurally: the `TARIFF_STATE_TRANSITIONS`
dictionary simply contains no state with an empty transition set that would
indicate finality. The server will cheerfully cycle through states forever,
as international trade negotiations do in practice.

### Implementation notes

- State is stored in `app.config["_TRADE_STATE"]` (server memory). A restart
  resets to PEACE -- the one mercy not afforded by the real world.
- Invalid transitions return 400 with the list of valid actions from the
  current state, so clients can discover available moves.
- Every transition response includes `"note": "There is no terminal state. This is by design."` as a gentle reminder.

## Default Tariff Schedule

| Rate | Origin | Reason |
|------|--------|--------|
| 25% | * (universal) | national-security |
| 145% | CN | unfair-trade |

**Blocked Countries (418):** KP

## Architecture

```
tariff_server/
  app.py      - Flask app factory, routes, tariff middleware
  tariffs.py  - Tariff schedule configuration
tests/
  test_basic_tariff.py   - Core tariff header & padding
  test_tariff_stacking.py - Multiplicative stacking
  test_status_codes.py   - 418, 402, 409, 507
  test_retaliatory.py    - Retaliatory tariffs
  test_exemptions.py     - Crawler, newsletter, trade deal exemptions
  test_negotiate.py      - NEGOTIATE method
  test_state_machine.py  - Escalation state machine, paused, effective dates
```

## License

MIT
