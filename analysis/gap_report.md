# Scanner Gap Analysis — vs Trade Team chart annotations

Source: `parsed/setups_vision.csv` (40 hand-annotated equity setups from Telegram, Nov 2022 – Nov 2024)

## 1. Pattern distribution (what they actually trade)

| Pattern (collapsed)                             | Count | Share |
|-------------------------------------------------|------:|------:|
| **Cup & Handle (all variants)**                 |   25  | 62.5% |
| Info-card / watchlist (symbol-only, no chart)   |   10  | 25.0% |
| Double Bottom + projected swing                 |    1  |  2.5% |
| Descending Triangle / Wedge breakout            |    1  |  2.5% |
| Post-breakout / HH-HL continuation              |    1  |  2.5% |
| Educational / illustration only                 |    2  |  5.0% |

**Take-away:** the group is essentially a Cup & Handle shop. Investing detector effort anywhere else is low ROI until C&H is dialled in.

## 2. Cup & Handle sub-shapes observed

| Sub-shape                                          | Count | Notes |
|----------------------------------------------------|------:|-------|
| Cup with **descending neckline** (handle sloping down) |  11   | The hallmark variant — Apollo, HDFC Bank, Cholafin, Tata Consumer, Metropolis, IBRealEst, Dishman, Jamna, BASF, Muthoot, HCLTECH |
| Cup with **flat / horizontal** neckline                |  10   | Texmaco, Tata Steel, Fusion, Wipro, Indigo Paints, SBIN, Indiabulls RE, Sarda, Graphite, Marico |
| Cup inside **ascending channel**                       |   1   | JSW Energy |
| Cup + horizontal resistance box                        |   1   | Sarda Energy |
| Multi-year monthly-TF cup                              |   1   | Dishman Carbogen Amcis |
| Cup that **failed** (false-breakout trap)              |   1   | Thermax — useful negative sample |

## 3. Detector vs reality — concrete gaps

Reading `weekly-swing-setup-scanner/patterns/cup_handle.py`:

### G1. **No model for a sloping neckline**  *(largest gap)*
`breakout_level = max(right_high, handle_high)` is a **horizontal** line. ~44% of the C&Hs in the sample have a clearly **downward-sloping** neckline running from left rim to right rim. The detector either:
- Uses the left rim → breakout level set too high → setup never flagged.
- Or accepts the lower right rim → flags breakout *before* the diagonal neckline is crossed.
**Fix:** fit a line `y = m*x + c` through left-rim high and right-rim high; use that line evaluated at *today* as the breakout level. Slope must be ≤ 0 (descending) or ~0 (flat).

### G2. **`handle_position >= 0.35` is too strict**
Several annotated handles pull back to mid-cup (NCC, Tata Consumer). 0.35 means handle low must sit in the **upper 65 %** of cup range. Hand-drawn handles often dip to ~50 %.
**Fix:** relax to 0.25, or compute handle position relative to the **right rim**, not absolute cup range.

### G3. **`cup_bars` window is fixed**
Daily: 120 bars (~6 mo). Weekly: 65 bars (~15 mo). Observed cups range from ~6 months (Wipro) to **multi-year** (Dishman monthly, Indigo Paints ~3 yr).
**Fix:** scan a *range* of cup lengths (e.g. 60 / 90 / 120 / 180 / 250 bars on daily) and pick the best-scoring one. Or add a monthly variant for the very long cups.

### G4. **`max_depth = 0.60` (daily) / 0.65 (weekly) — too shallow**
NCC LTD cup runs from ~120 to ~20 (≈83% drop). Yes Bank from ~22 to ~10 (54%). Indigo Paints from ~1750 to ~1000 (~43%). Deep multi-year bases will be rejected.
**Fix:** raise `max_depth` to 0.85 (or remove it entirely for the weekly/monthly variant).

### G5. **`near_pct = 8%` (daily) misses the "for swing" calls**
The most valuable setups in the chat are *pre-breakout* alerts — price still 5-15% below neckline. 8 % is too tight to catch them early.
**Fix:** introduce a **WATCH** status at `near_pct = 0.15` (15% below), separate from **NEAR** (8%) and **BREAKOUT** (above neckline).

### G6. **No timeframe other than daily / weekly**
Sample includes 1× monthly (Dishman 44% target), 1× 4H (Sarda), 1× 3H (JSW Energy). Group does trade intraday TF for swings.
**Fix:** add monthly resample (`_resample_monthly`) and run cup detector on it. Intraday TFs are out-of-scope for a "weekly" scanner — leave them out.

### G7. **Volume confirmation is reported but never used in filtering**
Marico chart is explicitly captioned "Check Volume" with a huge spike candle. Current scorer adds a flat +15 if `volume_ok`. Group treats volume as a **must-have for confirmation**.
**Fix:** in `_score`, double the volume bonus, and gate `BREAKOUT` status on it (`status = BREAKOUT` requires `volume_ok = True`; otherwise demote to `NEAR`).

### G8. **No Double-Bottom-with-projected-target pattern**
IFB Agro chart shows a textbook double bottom with the second leg projected upward — this is *swing-trading 101* and is missing. The existing `detect_double_bottom` exists but doesn't project a target from neckline distance.
**Fix:** target = neckline + (neckline − bottom). Verify the existing detector does this.

### G9. **No detector for descending-triangle / wedge breakouts**
Zensartech chart shows a clear converging-triangle breakout. The existing `detect_triangle` may or may not catch it — needs verification, but at minimum the **descending wedge → upside break** variant is a distinct pattern worth its own detector.

### G10. **No "false breakout" guard**
Thermax was explicitly tagged "False Breakout Trap" — the team avoided it. Common heuristic: require **2 consecutive closes** above neckline + above-average volume on at least one of them. Current detector flags as soon as price > breakout.
**Fix:** in `_detect_pattern`, when `current_price > breakout_level`, also verify the previous bar closed above breakout — otherwise downgrade to NEAR.

## 4. Recommended next steps (ranked by impact)

1. **G1 — sloping-neckline cup detector.** Highest ROI; ~44 % of their setups currently invisible.
2. **G5 — WATCH status with 15 % proximity.** Surfaces the "for swing" pipeline earlier.
3. **G3 — variable cup length sweep.** Catches multi-year bases.
4. **G7 — gate BREAKOUT on volume.** Reduces false signals.
5. **G2 — relax `handle_position` to 0.25.**
6. **G10 — 2-close confirmation rule.**
7. Add monthly-TF variant (G6).
8. Verify / extend double-bottom and triangle detectors (G8, G9).

All work should land in `scanner-training/tuned_patterns/` as **copies** of the originals; only after validation do we propose porting to `weekly-swing-setup-scanner/`.

## 5. Validation plan (next pass)

For each fix:
- Take the sub-set of annotated setups it should newly catch.
- Replay the tuned detector at the historical date (need to extend `_fetch_nse` to support `end_date` parameter).
- Confirm it fires; confirm flat-neckline cups still fire as before (no regression).
- Score before/after and report precision vs recall vs current detector.
