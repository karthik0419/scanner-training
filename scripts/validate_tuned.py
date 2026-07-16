"""
Validate the tuned Cup & Handle detector against the hand-annotated sample.

For each row in parsed/setups_vision.csv where pattern == Cup & Handle:
  - Fetch ~2y of daily data ending on the message date (yfinance)
  - Resample weekly
  - Run BOTH the production detector and the tuned detector
  - Record what each said + which neckline kind the chart had

Output: analysis/validation.csv with one row per annotated setup.
"""
import os, sys, csv, warnings
warnings.filterwarnings("ignore")

ROOT  = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCAN  = os.path.abspath(os.path.join(ROOT, "..", "weekly-swing-setup-scanner"))
sys.path.insert(0, SCAN)
sys.path.insert(0, ROOT)

from datetime import date, timedelta, datetime
import pandas as pd
import yfinance as yf

# Production detector (read-only import)
from patterns.cup_handle import detect_cup_handle as prod_daily
from patterns.cup_handle import detect_cup_handle_weekly as prod_weekly
# Tuned detector
from tuned_patterns.cup_handle import detect_cup_handle as tuned_daily
from tuned_patterns.cup_handle import detect_cup_handle_weekly as tuned_weekly


# ---- yfinance symbol map for the few NSE tickers that need it ----
YF_OVERRIDE = {
    "TEXMACORAIL": "TEXRAIL.NS",
    "INDIGOPNTS":  "INDIGOPNTS.NS",
    "IBREALEST":   "IBREALEST.NS",
    "JAMNAAUTO":   "JAMNAAUTO.NS",
    "GRAPHITE":    "GRAPHITE.NS",
    "BASF":        "BASF.NS",
    "MUTHOOTFIN":  "MUTHOOTFIN.NS",
    "SARDAEN":     "SARDAEN.NS",
    "DISHMAN":     "DISHMAN.NS",
    "METROPOLIS":  "METROPOLIS.NS",
    "TATACONSUM":  "TATACONSUM.NS",
    "INDTONERS":   "INDOTECH.NS",  # likely wrong — flag
    "FUSION":      "FUSION.NS",
    "IFBAGRO":     "IFBAGRO.NS",
    "ZENSARTECH":  "ZENSARTECH.NS",
    "BAJFINANCE":  "BAJFINANCE.NS",
    "APOLLOHOSP":  "APOLLOHOSP.NS",
    "BIRLACABLE":  "BIRLACABLE.NS",
}


def yf_symbol(sym):
    if sym in YF_OVERRIDE: return YF_OVERRIDE[sym]
    return sym + ".NS"


def fetch_to_date(symbol, end_date, years=2):
    """Fetch daily OHLCV ending at `end_date`."""
    start = end_date - timedelta(days=365 * years)
    try:
        df = yf.download(yf_symbol(symbol),
                         start=start.isoformat(),
                         end=(end_date + timedelta(days=1)).isoformat(),
                         interval="1d", progress=False, auto_adjust=True)
        if df is None or df.empty: return None
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
        df.index = pd.to_datetime(df.index).tz_localize(None).normalize()
        return df[["Open","High","Low","Close","Volume"]].dropna()
    except Exception as e:
        print(f"  fetch err {symbol}: {e}")
        return None


def resample_weekly(df):
    return (df.resample("W")
              .agg({"Open":"first","High":"max","Low":"min","Close":"last","Volume":"sum"})
              .dropna())


def fmt(res):
    if not res: return ""
    return f"{res.get('status','')}:{res.get('cup_depth_pct','')}%"


def main():
    in_csv  = os.path.join(ROOT, "parsed", "setups_vision.csv")
    out_csv = os.path.join(ROOT, "analysis", "validation.csv")
    os.makedirs(os.path.dirname(out_csv), exist_ok=True)

    rows = list(csv.DictReader(open(in_csv, encoding="utf-8")))
    rows = [r for r in rows if r["pattern"].startswith("Cup & Handle") and r["symbol"] not in ("UNKNOWN","NIFTY50")]
    print(f"Cup & Handle samples to validate: {len(rows)}")

    out = []
    for r in rows:
        sym = r["symbol"]
        try:
            end = datetime.fromisoformat(r["ts"]).date()
        except Exception:
            end = date.fromisoformat(r["ts"][:10])

        df = fetch_to_date(sym, end, years=2)
        if df is None or len(df) < 140:
            print(f"  {sym} {end}  -- no data")
            out.append({**r, "fetched": "NO", "prod_daily":"", "prod_weekly":"", "tuned_daily":"", "tuned_weekly":"", "verdict":"no-data"})
            continue

        dfw = resample_weekly(df)

        pd_  = prod_daily(df)
        pw_  = prod_weekly(dfw)
        td_  = tuned_daily(df)
        tw_  = tuned_weekly(dfw)

        prod_hit  = bool(pd_ or pw_)
        tuned_hit = bool(td_ or tw_)
        if   not prod_hit and tuned_hit:     verdict = "NEW-CATCH"
        elif prod_hit and not tuned_hit:     verdict = "REGRESSION"
        elif prod_hit and tuned_hit:         verdict = "BOTH-HIT"
        else:                                verdict = "BOTH-MISS"

        print(f"  {sym:<14} {end} | prod={fmt(pd_) or '-'} {fmt(pw_) or '-'} | tuned={fmt(td_) or '-'} {fmt(tw_) or '-'} | {verdict}")

        out.append({
            "ts": r["ts"], "symbol": sym, "pattern": r["pattern"],
            "fetched": "YES",
            "prod_daily":  fmt(pd_),
            "prod_weekly": fmt(pw_),
            "tuned_daily": fmt(td_),
            "tuned_weekly":fmt(tw_),
            "tuned_neckline": (td_ or tw_ or {}).get("neckline_kind",""),
            "verdict": verdict,
        })

    with open(out_csv, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["ts","symbol","pattern","fetched","prod_daily","prod_weekly","tuned_daily","tuned_weekly","tuned_neckline","verdict"], extrasaction="ignore")
        w.writeheader(); w.writerows(out)

    # Aggregate
    from collections import Counter
    v = Counter(r["verdict"] for r in out)
    print(f"\nSummary:")
    for k in ("NEW-CATCH","BOTH-HIT","BOTH-MISS","REGRESSION","no-data"):
        print(f"  {k:<12} {v.get(k,0)}")
    print(f"\nSaved -> {out_csv}")


if __name__ == "__main__":
    main()
