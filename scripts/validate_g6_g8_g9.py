"""
Test G6 (monthly), G8 (double bottom), G9 (wedge) against the specific
annotated samples + a regression sweep on the full C&H set.
"""
import os, sys, csv, warnings
warnings.filterwarnings("ignore")

ROOT  = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCAN  = os.path.abspath(os.path.join(ROOT, "..", "weekly-swing-setup-scanner"))
sys.path.insert(0, SCAN)
sys.path.insert(0, ROOT)

from scripts.validate_tuned import fetch_to_date, resample_weekly
from tuned_patterns.cup_handle_monthly import detect_cup_handle_monthly, resample_monthly
from tuned_patterns.double_bottom      import detect_double_bottom as tuned_db
from tuned_patterns.wedge              import detect_descending_wedge
from patterns.double_top_bottom        import detect_double_bottom as prod_db
from patterns.triangle                 import detect_triangle as prod_tri

from datetime import datetime, date


def fmt(res):
    if not res: return "-"
    s = res.get('status','')
    extra = ""
    if 'window' in res: extra = f" w={res['window']}"
    if 'cup_bars_used' in res: extra = f" w={res['cup_bars_used']}"
    return f"{s}{extra}"


def main():
    # --- Target cases from setups_vision.csv ---
    targets = [
        # G6 monthly cups
        ("DISHMAN",   "2024-02-27", "monthly C&H — yfinance unavailable, skip"),
        ("INDIGOPNTS","2023-11-21", "multi-year cup (already caught on weekly, retest monthly)"),
        ("JSWENERGY", "2024-01-09", "multi-year base"),
        # G8 double bottom
        ("IFBAGRO",   "2024-01-04", "double bottom with projection"),
        # G9 wedge
        ("ZENSARTECH","2023-06-21", "descending wedge breakout"),
    ]

    print(f"{'='*80}\nG6/G8/G9 — direct target tests\n{'='*80}")
    out = []
    for sym, ds, note in targets:
        end = date.fromisoformat(ds)
        df = fetch_to_date(sym, end, years=5)
        if df is None or len(df) < 60:
            print(f"  {sym:<12} {ds}  -- no data ({note})")
            out.append({"symbol":sym,"date":ds,"test":note,"result":"no-data"})
            continue

        dfm = resample_monthly(df)
        dfw = resample_weekly(df)

        monthly = detect_cup_handle_monthly(dfm)
        db_t    = tuned_db(df)
        db_p    = prod_db(df)
        wedge   = detect_descending_wedge(df)
        tri_p   = prod_tri(df)

        print(f"\n  {sym:<12} {ds}  ({note})")
        print(f"     G6 monthly cup : {fmt(monthly)}")
        print(f"     G8 tuned DB    : {fmt(db_t)}     (prod DB: {fmt(db_p)})")
        print(f"     G9 wedge       : {fmt(wedge)}     (prod tri: {fmt(tri_p)})")

        out.append({"symbol":sym,"date":ds,"test":note,
                    "monthly":fmt(monthly),"db_tuned":fmt(db_t),"db_prod":fmt(db_p),
                    "wedge":fmt(wedge),"tri_prod":fmt(tri_p)})

    # --- Regression check: monthly on the C&H samples should NEVER trigger when
    # production weekly didn't, on tickers where the chart wasn't monthly ---
    print(f"\n{'='*80}\nRegression sweep — monthly detector on existing C&H sample\n{'='*80}")
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT,"parsed","setups_vision.csv"), encoding="utf-8"))
            if r["pattern"].startswith("Cup & Handle") and r["symbol"] not in ("UNKNOWN","NIFTY50")]
    monthly_extra = 0
    for r in rows:
        sym = r["symbol"]
        try: end = datetime.fromisoformat(r["ts"]).date()
        except Exception: end = date.fromisoformat(r["ts"][:10])
        df = fetch_to_date(sym, end, years=5)
        if df is None: continue
        m = detect_cup_handle_monthly(resample_monthly(df))
        if m:
            print(f"  {sym:<12} {end}  monthly={fmt(m)}")
            monthly_extra += 1
    print(f"\n  Monthly detector additionally fired on {monthly_extra} / {len(rows)} C&H samples")

    # save
    with open(os.path.join(ROOT,"analysis","validation_g6_g8_g9.csv"),"w",newline="",encoding="utf-8") as f:
        if out:
            w = csv.DictWriter(f, fieldnames=list({k for r in out for k in r}), extrasaction="ignore")
            w.writeheader(); w.writerows(out)
    print(f"\nSaved -> analysis/validation_g6_g8_g9.csv")


if __name__ == "__main__":
    main()
