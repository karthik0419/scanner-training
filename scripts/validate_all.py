"""
Validate prod vs tuned-v1 (G1+G2+G4+G5) vs tuned-full (+G3+G7+G10)
against the hand-annotated sample.
"""
import os, sys, csv, warnings
warnings.filterwarnings("ignore")

ROOT  = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCAN  = os.path.abspath(os.path.join(ROOT, "..", "weekly-swing-setup-scanner"))
sys.path.insert(0, SCAN)
sys.path.insert(0, ROOT)

from scripts.validate_tuned import fetch_to_date, resample_weekly  # reuse
from patterns.cup_handle import detect_cup_handle as prod_d, detect_cup_handle_weekly as prod_w
from tuned_patterns.cup_handle      import detect_cup_handle as v1_d,   detect_cup_handle_weekly as v1_w
from tuned_patterns.cup_handle_full import detect_cup_handle as full_d, detect_cup_handle_weekly as full_w

from datetime import datetime, date
from collections import Counter


def fmt(res):
    if not res: return "-"
    return f"{res.get('status','')}:{res.get('cup_depth_pct','')}%"


def hit(daily, weekly): return bool(daily or weekly)


def main():
    in_csv  = os.path.join(ROOT, "parsed", "setups_vision.csv")
    out_csv = os.path.join(ROOT, "analysis", "validation_all.csv")
    rows = [r for r in csv.DictReader(open(in_csv, encoding="utf-8"))
            if r["pattern"].startswith("Cup & Handle") and r["symbol"] not in ("UNKNOWN","NIFTY50")]
    print(f"Cup & Handle samples: {len(rows)}\n")

    out = []
    for r in rows:
        sym = r["symbol"]
        try: end = datetime.fromisoformat(r["ts"]).date()
        except Exception: end = date.fromisoformat(r["ts"][:10])

        df = fetch_to_date(sym, end, years=3)  # 3y for longer cup sweep
        if df is None or len(df) < 140:
            print(f"  {sym:<12} {end}  -- no data")
            continue
        dfw = resample_weekly(df)

        p_d,  p_w  = prod_d(df),  prod_w(dfw)
        v_d,  v_w  = v1_d(df),    v1_w(dfw)
        f_d,  f_w  = full_d(df),  full_w(dfw)

        prod_hit = hit(p_d, p_w)
        v1_hit   = hit(v_d, v_w)
        full_hit = hit(f_d, f_w)

        full_d_status = (f_d or {}).get("status","-")
        full_w_status = (f_w or {}).get("status","-")

        print(f"  {sym:<12} {end} | prod {fmt(p_d):>14}/{fmt(p_w):<14} | v1 {fmt(v_d):>14}/{fmt(v_w):<14} | full {fmt(f_d):>14}/{fmt(f_w):<14}")

        out.append({
            "ts": r["ts"], "symbol": sym, "pattern": r["pattern"],
            "prod_daily": fmt(p_d), "prod_weekly": fmt(p_w), "prod_hit": prod_hit,
            "v1_daily":   fmt(v_d), "v1_weekly":   fmt(v_w), "v1_hit":   v1_hit,
            "full_daily": fmt(f_d), "full_weekly": fmt(f_w), "full_hit": full_hit,
            "full_d_cup_bars": (f_d or {}).get("cup_bars_used",""),
            "full_w_cup_bars": (f_w or {}).get("cup_bars_used",""),
            "full_d_neckline": (f_d or {}).get("neckline_kind",""),
            "full_w_neckline": (f_w or {}).get("neckline_kind",""),
        })

    fields = ["ts","symbol","pattern",
              "prod_daily","prod_weekly","prod_hit",
              "v1_daily","v1_weekly","v1_hit",
              "full_daily","full_weekly","full_hit",
              "full_d_cup_bars","full_w_cup_bars",
              "full_d_neckline","full_w_neckline"]
    with open(out_csv,"w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore")
        w.writeheader(); w.writerows(out)

    # Summary table
    def hits(key): return sum(1 for r in out if r[key])
    n = len(out)
    print(f"\n{'='*60}")
    print(f"  Sample size: {n}")
    print(f"  prod  hits : {hits('prod_hit')}  ({hits('prod_hit')/n*100:.0f}%)")
    print(f"  v1    hits : {hits('v1_hit')}  ({hits('v1_hit')/n*100:.0f}%)")
    print(f"  full  hits : {hits('full_hit')}  ({hits('full_hit')/n*100:.0f}%)")
    print(f"\n  prod -> v1 :  new={sum(1 for r in out if r['v1_hit'] and not r['prod_hit'])}  "
          f"lost={sum(1 for r in out if r['prod_hit'] and not r['v1_hit'])}")
    print(f"  v1 -> full :  new={sum(1 for r in out if r['full_hit'] and not r['v1_hit'])}  "
          f"lost={sum(1 for r in out if r['v1_hit'] and not r['full_hit'])}")
    print(f"  prod -> full: new={sum(1 for r in out if r['full_hit'] and not r['prod_hit'])}  "
          f"lost={sum(1 for r in out if r['prod_hit'] and not r['full_hit'])}")

    # G7+G10 effect: how many BREAKOUTs got downgraded
    full_brk_d = sum(1 for r in out if r['full_daily'].startswith('BREAKOUT'))
    full_brk_w = sum(1 for r in out if r['full_weekly'].startswith('BREAKOUT'))
    full_near_d = sum(1 for r in out if r['full_daily'].startswith('NEAR'))
    full_watch = sum(1 for r in out if 'WATCH' in r['full_daily'] or 'WATCH' in r['full_weekly'])
    print(f"\n  full status mix:  BREAKOUT(d/w)={full_brk_d}/{full_brk_w}  NEAR(d)={full_near_d}  WATCH(any)={full_watch}")

    # Cup-length sweep usage
    cb_used = Counter(r['full_d_cup_bars'] for r in out if r['full_d_cup_bars'])
    cw_used = Counter(r['full_w_cup_bars'] for r in out if r['full_w_cup_bars'])
    print(f"\n  G3 daily cup_bars picked: {dict(cb_used)}")
    print(f"  G3 weekly cup_bars picked: {dict(cw_used)}")

    print(f"\nSaved -> {out_csv}")


if __name__ == "__main__":
    main()
