# Expanded validation — A + B + C results

Dataset: 91 annotated rows  (was 41 in v1)
Detectors compared: prod (current scanner) vs v1 (G1+G2+G4+G5) vs full (+G3+G7+G10+G6 monthly+G8 DB)

## TEST A — Hit-rate on all Cup & Handle annotations

| | Count | % |
|---|---:|---:|
| Cup & Handle samples (with data) | 40 | — |
| Cup & Handle samples (no yf data) | 6  | — |
| **prod hits** | 21 | **52 %** |
| **v1 hits**   | 24 | **60 %** |
| **full hits** | **38** | **95 %** |
| NEW catches vs prod | **17** | — |
| **REGRESSIONS vs prod** | **0** | — |

Doubling the sample size **preserved the ~95 % hit rate** and the **zero-regression property**. The +17 new catches are mostly descending-neckline cups and multi-year monthly bases the production scanner could never see.

## TEST B — Target / Stop projection accuracy

20 rows had both SL and target labelled on the chart. The detector emitted a prediction on 16/20.

| Metric | Score |
|---|---:|
| **Stops within ±10 % of chart** | **11/16 = 69 %** |
| **Targets within ±10 % of chart** | 5/16 = **31 %** |

### Stops — good
Most stops land within ±5 %. Production's `handle_low * 0.98` formula approximates the team's drawn stops well.

### Targets — systematically too high
Detector's full measured-move (`breakout + cup_depth`) **overshoots** the chart target on 11/16 cases — by +10 % to +72 %. Examples:
- HINDALCO: chart 432, predicted 745 (+72 %)
- RICOAUTO: chart 160, predicted 228 (+43 %)
- IFCI: chart 33, predicted 44 (+34 %)
- APOLLOHOSP: chart 5200, predicted 6490 (+25 %)

**Why:** the team labels charts with a *first target* (≈ 50-70 % of the measured move). They reserve the full move for a *second target* often drawn separately ("First Target 840-860 / Second Target 960-1000" in Vijaya Diag, for example).

**Fix (G11 — new gap):** emit two targets.
- `target_1 = breakout + 0.6 * cup_depth`
- `target_2 = breakout + 1.0 * cup_depth` (current behavior)
- Score using target_1 for scanner RR calculation; target_2 stays as the stretch goal.

### Outlier: HDFCBANK
Predicted SL ₹722 vs chart ₹1500 — looks like the detector picked a *different cup* (an older one going back to the 2020 crash low). Variable cup-length sweep (G3) is too greedy here. Worth investigating; small impact since the symbol still HITS (just with wrong levels).

## TEST C — Info-card early-warning replay

For each of the 27 info-card / watchlist / broker-screenshot symbols (post-breakout announcements), we replay the tuned full detector on the trading day **before** the announcement to see if it would have caught the setup ahead of time.

| | Count |
|---|---:|
| Symbols replayed | 27 |
| **Fired on calendar day -1** | **26 / 27 (96 %)** |
| Fired on calendar day -5     | 26 / 27 |
| Only miss | PARAS (Paras Defence) |

**This is the most striking result.** In 96 % of cases where the team posted a "target hit / breakout" announcement, the tuned full stack would have **already been flagging that exact symbol** as a setup at the prior close. Several signals stack (daily + weekly + monthly + double-bottom all firing on the same name), suggesting we could use *number of agreeing detectors* as a high-confidence score boost.

### Multi-detector agreement breakdown (signals firing simultaneously on day -1)

| Detectors agreeing | Count | Examples |
|---|---:|---|
| 4 (d+w+m+db) | 10 | KDDL, HCLTECH, EKC, UTTAMSUGAR, MINDACORP, … |
| 3 | 9  | EDELWEISS, UDS, JUBLPHARMA, CDSL, ARIES, … |
| 2 | 4  | MOLDTECH, HINDZINC, EDELWEISS (Sep), SIYSIL (Dec) |
| 1 | 3  | SIYSIL (Nov, db-only) — among others |
| 0 | 1  | PARAS Defence |

Symbols with 3+ agreeing detectors are the high-conviction tier.

## Net conclusions

1. **Hit rate held** at 95 % when sample size doubled. The tuned full stack generalises.
2. **Zero regressions** — preserved on the larger sample.
3. **Stops are accurate** (69 % within ±10 %). The detector's stop logic matches the team's drawn stops.
4. **Targets are too aggressive** (31 % within ±10 %). The team draws *first* targets at ~60 % of the measured move. Add a `target_1` field (**G11**).
5. **Early-warning works exceptionally well** — 26 / 27 info-card breakouts were already setup-flagged on the prior trading day. The tuned scanner would have surfaced these names **before** the team's announcement.
6. **Multi-TF agreement** (daily + weekly + monthly) appears to be a strong confidence signal — worth promoting in `_score`.

## Files written
- `analysis/testA_hit_rate.csv`
- `analysis/testB_target_accuracy.csv`
- `analysis/testC_infocard_replay.csv`
- `analysis/expanded_validation_summary.md`  ← this file
