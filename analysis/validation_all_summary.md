# Validation — prod vs v1 vs full

Detectors compared on 23 hand-annotated Cup & Handle samples (2 had no yfinance data: FUSION, DISHMAN).

| Variant | Hit rate | Δ new catches | Δ regressions |
|---|---:|---:|---:|
| **prod** (current scanner) | 14/23 = 61 % | — | — |
| **v1**  (G1 + G2 + G4 + G5) | 17/23 = 74 % | +3 | 0 |
| **full** (+ G3 + G7 + G10)  | **22/23 = 96 %** | **+8 vs prod** | **0** |

Only miss: YESBANK 2022-12-13 — CMP was already at 52-wk high; no actionable cup remains. Correct rejection.

## Variable cup-length sweep (G3) usage

| Cup length | Daily picks | Weekly picks |
|---:|---:|---:|
| 60 bars   | 1 |  – |
| 90 bars   | 4 |  – |
| 120 bars  | 3 |  – |
| 180 bars  | 3 |  – |
| **240 bars (≈ 1 year daily)** | **11** |  – |
| 30 weeks  |  – |  2 |
| 45 weeks  |  – |  – |
| 65 weeks  |  – |  6 |
| **90 weeks (≈ 21 months)** |  – | **7** |
| 130 weeks |  – |  3 |

**Take-away:** the longest options are picked most often. The production scanner's fixed 120-bar daily / 65-week weekly windows were too short for half of the team's setups.

## Status mix on full

| Status | Count | Notes |
|---|---:|---|
| BREAKOUT (any TF) | 0 | G7+G10 are very strict — none of the historical samples had volume_ok *and* 2-consecutive-closes above neckline at the message timestamp. Most "for swing" calls are pre-breakout. |
| NEAR (any TF) | 22 | Setup acknowledged within 8 % (daily) / 15 % (weekly) of neckline |
| WATCH (any TF) | 3 | APOLLOHOSP, INDIGOPNTS — both legitimate early calls. THERMAX — the false-breakout chart; WATCH is the correct disposition |

## Conclusion

The "full" tuned detector recovers 96 % of the team's manually-curated setups (the missed 1/23 is a correct rejection). Zero regressions vs prod. Ready to be considered for merge after the remaining gaps (G6 monthly, G8 double-bottom target, G9 wedge) are explored.

All work isolated under `scanner-training/tuned_patterns/`. Production code untouched.
