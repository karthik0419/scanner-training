# Expanded ground-truth set — stats

**Total annotated rows:** 91  (was 41 in v1)
**Usable equity rows:** 82
**Rows with full SL + target labelled:** 20  ← perfect for target-accuracy validation

## Pattern distribution (full corpus)

| Category | Count | % of usable |
|---|---:|---:|
| Cup & Handle (descending neckline)        | 27 | 32.9 % |
| **Info card (post-breakout symbol tag)**  | 23 | 28.0 % |
| Cup & Handle (flat neckline)              | 11 | 13.4 % |
| Cup & Handle (other)                      |  8 |  9.8 % |
| Watchlist screenshot                      |  4 |  4.9 % |
| Channel breakout                          |  2 |  2.4 % |
| Ascending triangle                        |  2 |  2.4 % |
| Descending triangle / wedge               |  1 |  1.2 % |
| Double bottom                             |  1 |  1.2 % |
| Post-breakout HH-HL                       |  1 |  1.2 % |
| BTST / Positional                         |  1 |  1.2 % |
| Broker P&L screenshot                     |  1 |  1.2 % |

## Pattern distribution (chart-only, excluding info-card noise)

54 rows contain an actual annotated chart. Within those:

| Pattern | Count | % of charts |
|---|---:|---:|
| **Cup & Handle (any neckline variant)**   | **46** | **85.2 %** |
| Channel breakout                          |  2 |  3.7 % |
| Ascending triangle                        |  2 |  3.7 % |
| Descending triangle / wedge               |  1 |  1.9 % |
| Double bottom                             |  1 |  1.9 % |
| Post-breakout HH-HL                       |  1 |  1.9 % |
| BTST / Positional                         |  1 |  1.9 % |

Within Cup & Handle (46 charts):
- Descending neckline : 27 (58.7 %)
- Flat neckline       : 11 (23.9 %)
- Other (slight tilt, with ascending channel, etc.) : 8 (17.4 %)

## Timeframe distribution

| TF | Count |
|---|---:|
| 1D     | 33 |
| 1W     | 15 |
| 1M     |  3 |
| 1H/3H/4H | 3 |
| (info-card, no TF) | 28 |

## New insights vs the 41-sample report

1. **Cup & Handle dominance confirmed** — even more pronounced in the expanded set (85 % of charts).
2. **Channel breakouts are real** — RVNL (descending channel) and KDDL (descending channel on weekly TF) both broke out on volume. Worth verifying the existing `detect_descending_channel` catches these dates.
3. **Ascending triangle on a pullback** (Ramco Cements) — different from textbook ascending triangle. Price pulls back to rising trendline near horizontal resistance. Production `detect_ascending_triangle` may not handle this geometry.
4. **Monthly TF is a real pattern, not edge case** — 3 explicit monthly-TF posts (Rico Auto, IBRealEst, Indiabulls Real Estate). Validates G6.
5. **Info-card / watchlist screenshots (~30 % of corpus)** — these are post-breakout *labels* not chart annotations. Cannot validate detector logic against them, but they're perfect for a different test: "would the scanner have flagged this symbol N trading days BEFORE the breakout was announced?"
6. **20 rows with full RR labelled** — first time we can validate target-projection accuracy, not just hit/miss.
7. **One explicit Darvas tag** (Paras Defence Feb 2025) — first time the team named the pattern in caption. Production has `detect_darvas_box` — worth verifying.

## Next-step options

A. **Stop extracting** — 91 rows is a strong sample. Pivot to:
   - Re-run validation_all.py on the expanded C&H set (now 46 charts vs 25 before)
   - Add a target-accuracy test using the 20 full-RR rows
   - Add an info-card-replay test: scan each info-card symbol on its date-1 close and see if any tuned detector would have flagged it
B. **Continue extracting** — ~220 more setup-intent photos remain in the worklist
C. **Both** — continue extraction in background while running the expanded validation in foreground

Recommendation: **A** — diminishing returns on extraction; the dataset already supports much more rigorous validation.
