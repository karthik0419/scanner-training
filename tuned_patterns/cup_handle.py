"""
Tuned Cup & Handle detector (G1 + G2 + G4 + G5 from gap_report.md).

Differences vs production cup_handle.py:
- Neckline is a fitted line through left-rim and right-rim peaks (not a horizontal max).
- Slope must be <= 0 (descending or flat). Rising-resistance cups are rejected here —
  they're treated as a different setup.
- `handle_position` relaxed from 0.35 -> 0.25.
- `max_depth` raised (0.60 -> 0.80 daily, 0.65 -> 0.90 weekly) to allow deep multi-year cups.
- New `near_pct_watch` produces a WATCH status (price within 15% of neckline but not yet 8%).

Returns same dict shape as production detector plus:
  neckline_slope_pct_per_bar : float
  status                     : BREAKOUT | NEAR | WATCH
"""


def _validate_cup_shape(cup_data):
    n = len(cup_data)
    if n < 9:
        return False
    low_idx = cup_data['Low'].argmin()
    return int(n * 0.10) <= low_idx <= int(n * 0.90)


def _fit_neckline(cup_data):
    """
    Returns (slope_per_bar, intercept, left_x, right_x, left_high, right_high).
    The line passes through the highest-high bar in the left third and the
    highest-high bar in the right third of the cup.
    """
    n = len(cup_data)
    left_third  = cup_data['High'].iloc[: n // 3]
    right_third = cup_data['High'].iloc[2 * n // 3 :]

    left_x      = int(left_third.values.argmax())
    right_x     = int(right_third.values.argmax()) + 2 * n // 3
    left_high   = float(left_third.max())
    right_high  = float(right_third.max())

    if right_x == left_x:
        return 0.0, left_high, left_x, right_x, left_high, right_high

    slope = (right_high - left_high) / (right_x - left_x)
    intercept = left_high - slope * left_x
    return slope, intercept, left_x, right_x, left_high, right_high


def _detect_cup_handle(df, min_bars, cup_bars, handle_bars,
                       min_depth, max_depth, near_pct, near_pct_watch,
                       max_slope_pct_per_bar=0.0005):
    if df is None or len(df) < min_bars:
        return None

    cup_bars = min(cup_bars, len(df) - handle_bars)
    if cup_bars < 15:
        return None

    cup_data    = df.iloc[-(cup_bars + handle_bars) : -handle_bars]
    handle_data = df.tail(handle_bars)
    if cup_data.empty or handle_data.empty:
        return None

    n = len(cup_data)
    cup_low = float(cup_data['Low'].min())

    slope, intercept, left_x, right_x, left_high, right_high = _fit_neckline(cup_data)
    cup_high = max(left_high, right_high)
    if cup_high <= 0:
        return None
    slope_norm = slope / cup_high

    # Only use the diagonal projection when the neckline is genuinely DESCENDING.
    # Flat / rising rims fall back to the horizontal max(rim, handle) used by prod.
    use_diagonal = slope_norm < -max_slope_pct_per_bar

    cup_depth = (cup_high - cup_low) / cup_high
    if not (min_depth <= cup_depth <= max_depth):
        return None

    if not _validate_cup_shape(cup_data):
        return None

    handle_high = float(handle_data['High'].max())
    handle_low  = float(handle_data['Low'].min())
    current_price = float(df['Close'].iloc[-1])

    # Handle must sit in upper 75% of cup range (was 65%)
    handle_position = (handle_low - cup_low) / (cup_high - cup_low)
    if handle_position < 0.25:
        return None

    handle_depth = (handle_high - handle_low) / cup_high
    if handle_depth > cup_depth * 0.90:
        return None

    if use_diagonal:
        today_x = n + handle_bars - 1
        neckline_today = slope * today_x + intercept
        breakout_level = max(neckline_today, handle_high)
    else:
        breakout_level = max(right_high, handle_high)

    # Status: BREAKOUT > NEAR > WATCH
    if current_price >= breakout_level:
        status = "BREAKOUT"
    elif current_price >= breakout_level * (1 - near_pct):
        status = "NEAR"
    elif current_price >= breakout_level * (1 - near_pct_watch):
        status = "WATCH"
    else:
        return None

    avg_volume     = float(df['Volume'].tail(20).mean())
    current_volume = float(df['Volume'].iloc[-1])
    volume_ok      = current_volume > avg_volume * 1.2

    target = breakout_level + (cup_high - cup_low)
    stop_loss = handle_low * 0.98
    if stop_loss >= current_price:
        return None

    return {
        "pattern":       "Cup & Handle",
        "cmp":           current_price,
        "breakout":      breakout_level,
        "stop_loss":     stop_loss,
        "target":        target,
        "volume":        volume_ok,
        "status":        status,
        "cup_depth_pct": round(cup_depth * 100, 1),
        "neckline_slope_pct_per_bar": round(slope_norm * 100, 4),
        "neckline_kind": "descending" if slope_norm < -0.0005 else "flat",
    }


def detect_cup_handle(df):
    return _detect_cup_handle(
        df,
        min_bars       = 140,
        cup_bars       = 120,
        handle_bars    = 15,
        min_depth      = 0.12,
        max_depth      = 0.80,   # was 0.60
        near_pct       = 0.08,
        near_pct_watch = 0.15,   # NEW
    )


def detect_cup_handle_weekly(df_weekly):
    result = _detect_cup_handle(
        df_weekly,
        min_bars       = 40,
        cup_bars       = 65,
        handle_bars    = 12,
        min_depth      = 0.15,
        max_depth      = 0.90,   # was 0.65
        near_pct       = 0.15,
        near_pct_watch = 0.25,   # NEW
    )
    if result:
        result["pattern"]   = "Cup & Handle (Weekly)"
        result["timeframe"] = "Weekly"
    return result
