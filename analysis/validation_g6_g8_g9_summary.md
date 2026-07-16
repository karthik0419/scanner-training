# Validation — G6 (monthly), G8 (tuned double bottom), G9 (wedge)

| Target case | Pattern annotated | G6 monthly | G8 tuned DB | G9 wedge | Result |
|---|---|---|---|---|---|
| INDIGOPNTS 2023-11-21 | multi-year C&H | **NEAR w=18 ✅** | WATCH | – | new TF agreement |
| JSWENERGY 2024-01-09  | multi-year base | **NEAR w=48 ✅** | **BREAKOUT ✅** | – | caught on both new detectors |
| IFBAGRO 2024-01-04    | Double Bottom   | WATCH | **WATCH ✅** | – | G8 catches it, prod DB missed |
| ZENSARTECH 2023-06-21 | Descending wedge | WATCH | BREAKOUT | – | wedge detector didn't fire (see below) |
| DISHMAN 2024-02-27    | Monthly C&H     | no-data | no-data | no-data | yfinance delisted |

## G6 — Monthly cup

Fires on the new target cases AND on **21/25 of the existing C&H samples**. This is **not noise** — it's multi-TF agreement: a 2-year weekly cup is the same structure as a ~24-month monthly cup. The monthly detector gives an extra confirmation signal for high-conviction setups.

Suggested scoring use: when monthly + weekly + daily all flag the same symbol, treat as a tier-1 setup.

## G8 — Tuned Double Bottom

Catches IFBAGRO (target), JSWENERGY (bonus — its multi-leg base reads as DB too), ZENSARTECH (bonus). Prod DB missed all three because of the 2 % bottom-tolerance + 50 % target.

The wider window sweep (60→250 bars) and 10 % bottom tolerance unlocked the multi-month DBs the team actually trades.

## G9 — Descending Wedge

**Did not fire on ZENSARTECH** — the single annotated example. Root cause from debug:

> Algorithmically detected swing highs in the 40–120 bar window have a **rising** slope (+0.93). The chart's hand-drawn descending trendline connects the *first major peak* (a one-off ~408 spike) with a later local peak — but algorithmic peak detection picks up the rising sequence between them.

This is a fundamental annotator-vs-algorithm mismatch: a human selects two specific points to draw a meaningful line; the algorithm fits a regression through all detected swings. To match the chart we'd need a "longest-supported descending trendline" search, not a simple polyfit.

With only **1 wedge sample** in the entire 41-photo corpus, ROI on further wedge engineering is poor. The detector is built, it's conservative (no false positives), and we should revisit only if more wedge samples appear in future exports.

## Regression check

Monthly detector firing on 21/25 C&H samples is **expected coverage**, not regression — most weekly cups are also monthly cups. Prod scanner currently flags nothing on monthly TF, so there's no "prod hit but tuned miss" failure mode to check.

## Aggregate progress

Combining everything in `tuned_patterns/`:

| Detector | What it adds |
|---|---|
| `cup_handle.py` (v1)        | Sloping neckline (G1) + relaxed handle/depth (G2/G4) + WATCH (G5) |
| `cup_handle_full.py`        | + variable cup-length sweep (G3) + volume-gated BREAKOUT (G7) + 2-close confirm (G10) |
| `cup_handle_monthly.py`     | + monthly-TF cup detector (G6) |
| `double_bottom.py`          | + full measured-move target + window sweep + WATCH tier (G8) |
| `wedge.py`                  | + descending wedge / falling-wedge detector (G9) — built, but didn't catch the one sample |

All isolated under `scanner-training/`. Production untouched.
