"""
Expanded validation suite — runs on the full 91-row annotated set.

Test A — Hit rate on all annotated Cup & Handle samples (prod vs v1 vs full)
Test B — Target-projection accuracy on rows with both stop & target labelled
Test C — Info-card replay: does the tuned full detector fire on these symbols
         on the trading day BEFORE the message? (early-warning capability)
"""
import os, sys, csv, warnings
warnings.filterwarnings("ignore")

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SCAN = os.path.abspath(os.path.join(ROOT, "..", "weekly-swing-setup-scanner"))
sys.path.insert(0, SCAN)
sys.path.insert(0, ROOT)

from datetime import datetime, date, timedelta
from collections import Counter
from scripts.validate_tuned import fetch_to_date, resample_weekly

# Production
from patterns.cup_handle import detect_cup_handle as prod_d, detect_cup_handle_weekly as prod_w
# Tuned
from tuned_patterns.cup_handle      import detect_cup_handle as v1_d,   detect_cup_handle_weekly as v1_w
from tuned_patterns.cup_handle_full import detect_cup_handle as full_d, detect_cup_handle_weekly as full_w
from tuned_patterns.cup_handle_monthly import detect_cup_handle_monthly, resample_monthly
from tuned_patterns.double_bottom      import detect_double_bottom as tuned_db


def fmt(res):
    if not res: return "-"
    return f"{res.get('status','')}:{res.get('cup_depth_pct','')}%"


def hit(d, w, m=None):
    return bool(d or w or m)


def parse_date(s):
    try: return datetime.fromisoformat(s).date()
    except Exception: return date.fromisoformat(s[:10])


# ---------------------------------------------------------------- TEST A
def test_a():
    print("\n" + "="*72)
    print("TEST A — Hit-rate on all annotated Cup & Handle samples")
    print("="*72)

    rows = [r for r in csv.DictReader(open(os.path.join(ROOT,"parsed","setups_vision.csv"), encoding="utf-8"))
            if r["pattern"] and r["pattern"].startswith("Cup & Handle")
            and r["symbol"] not in ("UNKNOWN","NIFTY50","NIFTY","BANKNIFTY","NONE","MULTI")]
    print(f"Cup & Handle samples: {len(rows)}\n")

    counts = Counter()
    out = []
    for r in rows:
        sym = r["symbol"]
        end = parse_date(r["ts"])
        df = fetch_to_date(sym, end, years=3)
        if df is None or len(df) < 140:
            counts["no-data"] += 1
            continue
        dfw = resample_weekly(df)
        dfm = resample_monthly(df)

        p_hit    = hit(prod_d(df), prod_w(dfw))
        v1_hit_  = hit(v1_d(df),  v1_w(dfw))
        full_hit = hit(full_d(df), full_w(dfw), detect_cup_handle_monthly(dfm))

        counts["total"] += 1
        if p_hit:    counts["prod"] += 1
        if v1_hit_:  counts["v1"]   += 1
        if full_hit: counts["full"] += 1
        if full_hit and not p_hit: counts["full-new-vs-prod"] += 1
        if p_hit and not full_hit: counts["full-lost-vs-prod"] += 1

        out.append({"ts":r["ts"], "symbol":sym, "neckline":r["pattern"].split("(")[-1].rstrip(")"),
                    "prod":p_hit, "v1":v1_hit_, "full":full_hit})

    n = counts["total"]
    print(f"  {'Sample size (with data)':<32} {n}")
    print(f"  {'No data':<32} {counts['no-data']}")
    print(f"  {'prod  hits':<32} {counts['prod']:>3}  ({counts['prod']/n*100:.0f}%)")
    print(f"  {'v1    hits':<32} {counts['v1']:>3}  ({counts['v1']/n*100:.0f}%)")
    print(f"  {'full  hits':<32} {counts['full']:>3}  ({counts['full']/n*100:.0f}%)")
    print(f"  {'NEW catches vs prod':<32} {counts['full-new-vs-prod']:>3}")
    print(f"  {'REGRESSIONS vs prod':<32} {counts['full-lost-vs-prod']:>3}")

    # Save details
    with open(os.path.join(ROOT,"analysis","testA_hit_rate.csv"),"w",newline="",encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
        w.writeheader(); w.writerows(out)
    return counts


# ---------------------------------------------------------------- TEST B
def test_b():
    print("\n" + "="*72)
    print("TEST B — Target-projection accuracy (rows with labelled SL+target)")
    print("="*72)

    rows = [r for r in csv.DictReader(open(os.path.join(ROOT,"parsed","setups_vision.csv"), encoding="utf-8"))
            if r["stop"] and r["target"] and r["symbol"] not in ("UNKNOWN","NIFTY50","NIFTY","BANKNIFTY","NONE","MULTI")]
    print(f"Rows with labelled SL+target: {len(rows)}\n")

    out = []
    tgt_within_10 = 0
    sl_within_10  = 0
    n_with_pred   = 0

    for r in rows:
        sym = r["symbol"]; end = parse_date(r["ts"])
        try: chart_tgt = float(r["target"]); chart_sl = float(r["stop"])
        except Exception: continue

        df = fetch_to_date(sym, end, years=3)
        if df is None or len(df) < 140: continue
        dfw = resample_weekly(df)

        res = full_d(df) or full_w(dfw)
        if not res: continue
        n_with_pred += 1

        pred_tgt = res["target"]
        pred_sl  = res["stop_loss"]
        tgt_err  = (pred_tgt - chart_tgt) / chart_tgt * 100
        sl_err   = (pred_sl  - chart_sl)  / chart_sl  * 100

        if abs(tgt_err) <= 10: tgt_within_10 += 1
        if abs(sl_err)  <= 10: sl_within_10  += 1

        print(f"  {sym:<12} {end} | chart tgt={chart_tgt:>8.1f} pred={pred_tgt:>8.1f}  err={tgt_err:+6.1f}%  |  chart sl={chart_sl:>7.1f} pred={pred_sl:>7.1f}  err={sl_err:+6.1f}%")
        out.append({"symbol":sym, "ts":r["ts"],
                    "chart_target":chart_tgt, "pred_target":round(pred_tgt,2), "target_err_pct":round(tgt_err,1),
                    "chart_sl":chart_sl, "pred_sl":round(pred_sl,2), "sl_err_pct":round(sl_err,1)})

    if n_with_pred:
        print(f"\n  Targets within ±10% of chart: {tgt_within_10}/{n_with_pred}  ({tgt_within_10/n_with_pred*100:.0f}%)")
        print(f"  Stops   within ±10% of chart: {sl_within_10}/{n_with_pred}  ({sl_within_10/n_with_pred*100:.0f}%)")

    if out:
        with open(os.path.join(ROOT,"analysis","testB_target_accuracy.csv"),"w",newline="",encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader(); w.writerows(out)


# ---------------------------------------------------------------- TEST C
def test_c():
    print("\n" + "="*72)
    print("TEST C — Info-card replay (does tuned scanner fire date-1?)")
    print("="*72)

    # Info-card / watchlist / broker-screenshot rows — post-breakout symbol tags
    rows = [r for r in csv.DictReader(open(os.path.join(ROOT,"parsed","setups_vision.csv"), encoding="utf-8"))
            if r["pattern"] and any(k in r["pattern"].lower() for k in ("info card","watchlist","broker"))
            and r["symbol"] not in ("UNKNOWN","NIFTY50","NIFTY","BANKNIFTY","NONE","MULTI")]
    print(f"Info-card symbols to replay: {len(rows)}\n")

    fired_d1 = 0
    fired_d5 = 0
    total = 0
    out = []
    for r in rows:
        sym = r["symbol"]; ann = parse_date(r["ts"])
        # Replay on the trading day BEFORE the post (rough — calendar day -1)
        for offset, label in [(1, "d-1"), (5, "d-5")]:
            end = ann - timedelta(days=offset)
            df = fetch_to_date(sym, end, years=3)
            if df is None or len(df) < 140:
                continue
            dfw = resample_weekly(df)
            dfm = resample_monthly(df)
            res_d = full_d(df); res_w = full_w(dfw); res_m = detect_cup_handle_monthly(dfm); res_db = tuned_db(df)
            fired = bool(res_d or res_w or res_m or res_db)
            if offset == 1:
                total += 1
                if fired: fired_d1 += 1
            else:
                if fired: fired_d5 += 1
            sigs = [("d",res_d),("w",res_w),("m",res_m),("db",res_db)]
            tag = "+".join(k for k,v in sigs if v) or "-"
            if offset == 1:
                print(f"  {sym:<12} ann={ann} {label} | {tag}")
                out.append({"symbol":sym, "announce_date":r["ts"], "offset":label, "tuned_signals":tag, "fired":fired})

    print(f"\n  Fired on d-1 (calendar): {fired_d1}/{total}  ({fired_d1/total*100:.0f}% if {total} else 0)")
    print(f"  Fired on d-5 (calendar): {fired_d5}/{total}")

    if out:
        with open(os.path.join(ROOT,"analysis","testC_infocard_replay.csv"),"w",newline="",encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(out[0].keys()))
            w.writeheader(); w.writerows(out)


if __name__ == "__main__":
    test_a()
    test_b()
    test_c()
