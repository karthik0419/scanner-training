# Validation — tuned Cup & Handle vs production

Detector under test: `scanner-training/tuned_patterns/cup_handle.py`
Sample: 25 hand-annotated Cup & Handle setups from `parsed/setups_vision.csv`
Method: for each setup, fetch 2-year daily window ending on the message date, run both detectors, compare.

## Results

| Verdict       | N  | Detail |
|---------------|---:|--------|
| BOTH-HIT      | 14 | Flat-neckline cups still detected ✅ no regressions |
| **NEW-CATCH** |  3 | APOLLOHOSP, JAMNAAUTO, THERMAX  ← G1 win |
| BOTH-MISS     |  6 | All verified to be post-breakout trade reports (CMP within 0.5–2.2 % of 52-wk high), not actionable setups — correct rejection |
| REGRESSION    |  0 | ✅ |
| No data       |  2 | FUSION & DISHMAN — yfinance ticker unavailable |

**Net signal: +3 true positives, 0 false negatives introduced.**

## What the new catches mean

- **APOLLOHOSP 2023-03-19** — textbook descending-neckline cup. Prod missed it (horizontal max() pinned neckline at ₹4800 left rim; price ₹4346 was >10% below). Tuned projected the diagonal forward and found the actual rim at ₹4500-ish, putting CMP within 8% → flagged NEAR. Exactly the gap G1 targets.
- **JAMNAAUTO 2024-03-03** — weekly descending neckline. Same mechanism.
- **THERMAX 2024-10-31** — the *false-breakout* chart. Tuned flagged it as **WATCH** (15% band), prod missed entirely. WATCH is appropriate: surface it for monitoring, don't trade yet. This validates the new tier.

## What's still uncaught
The 6 BOTH-MISS are all "trade report" posts — Telegram captions like "First Target hit" — where the breakout has already played out. A detector for *active* setups shouldn't fire on these. No further work needed for this class.

## Recommendation
Port `tuned_patterns/cup_handle.py` to `weekly-swing-setup-scanner/patterns/cup_handle.py`. Change is:
- Diagonal neckline projection when slope is meaningfully descending
- WATCH status at 15 % (daily) / 25 % (weekly) below neckline
- `max_depth` 0.60 → 0.80 daily, 0.65 → 0.90 weekly
- `handle_position` floor 0.35 → 0.25

No production code has been touched yet. Awaiting approval to port.
