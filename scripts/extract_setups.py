"""
Extract setup signals from parsed Telegram messages.

Two outputs:
1. parsed/setups_text.csv      — setups extracted from message text (regex)
2. parsed/vision_worklist.csv  — photos that need vision-based extraction
                                  (chart images posted with swing/setup intent)

Most of this group's actual equity-swing setups live INSIDE the chart photos
(hand-drawn cup&handle, H&S, channels). Text mostly contains intraday Nifty/BN
commentary. So the worklist is the more important output.
"""
import os, csv, re
from collections import Counter

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
IN_CSV  = os.path.join(ROOT, "parsed", "messages.csv")
OUT_TXT = os.path.join(ROOT, "parsed", "setups_text.csv")
OUT_VIS = os.path.join(ROOT, "parsed", "vision_worklist.csv")

# Keywords signalling a setup intent (not just commentary)
SETUP_KW = re.compile(
    r"\b("
    r"swing|btst|positional|"
    r"buy above|sell below|breakout|break out|"
    r"entry|sl\b|stop ?loss|tgt|target|cmp|"
    r"for swing|for positional"
    r")\b",
    re.I,
)

# Index / options chatter — exclude unless paired with a stock setup
INDEX_RE = re.compile(r"\b(nifty|banknifty|bank nifty|finnifty|sensex)\b", re.I)

# Promo / spam markers
PROMO_RE = re.compile(
    r"(premium channel|whatsapp|wa\.me|upi|monthly|fee|youtube\.com|instagram|join now|book your seat)",
    re.I,
)

# Level extraction
LEVEL_RE  = re.compile(r"\b(?:sl|tgt|target|entry|cmp)\s*[:=]?\s*(\d{2,6}(?:\.\d{1,2})?)", re.I)
NUMBER_RE = re.compile(r"\b(\d{2,6}(?:\.\d{1,2})?)\b")

# Pattern names mentioned
PATTERNS = {
    "cup_handle":      re.compile(r"\bcup\s*(?:&|and|n)?\s*handle\b", re.I),
    "head_shoulders":  re.compile(r"\bhead\s*(?:&|and)?\s*shoulder", re.I),
    "double_bottom":   re.compile(r"\bdouble\s*bottom\b", re.I),
    "double_top":      re.compile(r"\bdouble\s*top\b", re.I),
    "triangle":        re.compile(r"\btriangle\b", re.I),
    "flag":            re.compile(r"\b(flag|pennant)\b", re.I),
    "channel":         re.compile(r"\bchannel\b", re.I),
    "darvas":          re.compile(r"\bdarvas\b", re.I),
    "vcp":             re.compile(r"\bvcp\b", re.I),
    "breakout":        re.compile(r"\bbreak(?:out| out)\b", re.I),
}


def classify(text):
    if not text: return None
    is_setup = bool(SETUP_KW.search(text))
    is_index = bool(INDEX_RE.search(text))
    is_promo = bool(PROMO_RE.search(text))
    if not is_setup: return None
    if is_promo: return None
    return "index" if is_index else "equity"


def main():
    rows = list(csv.DictReader(open(IN_CSV, encoding="utf-8")))

    text_rows = []
    vision_rows = []
    pattern_counts = Counter()

    for r in rows:
        kind = classify(r["text"])
        photo = r["photo"]
        text  = r["text"] or ""

        # Vision worklist: any message with a photo + setup-ish caption
        if photo and (kind or re.search(r"\b(swing|trade|target|buy|sell)\b", text, re.I)):
            vision_rows.append({
                "msg_id":  r["msg_id"],
                "ts":      r["ts"],
                "photo":   photo,
                "caption": text[:300],
                "kind":    kind or "unknown",
            })

        if kind:
            # extract levels
            levels = LEVEL_RE.findall(text)
            patterns = [k for k, rx in PATTERNS.items() if rx.search(text)]
            for p in patterns:
                pattern_counts[p] += 1

            text_rows.append({
                "msg_id":  r["msg_id"],
                "ts":      r["ts"],
                "kind":    kind,
                "text":    text,
                "levels":  ";".join(levels),
                "patterns":";".join(patterns),
                "photo":   photo,
            })

    with open(OUT_TXT, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["msg_id","ts","kind","text","levels","patterns","photo"])
        w.writeheader(); w.writerows(text_rows)

    with open(OUT_VIS, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["msg_id","ts","photo","caption","kind"])
        w.writeheader(); w.writerows(vision_rows)

    print(f"Text setups extracted   : {len(text_rows)}")
    print(f"  equity                : {sum(1 for r in text_rows if r['kind']=='equity')}")
    print(f"  index                 : {sum(1 for r in text_rows if r['kind']=='index')}")
    print(f"  with explicit levels  : {sum(1 for r in text_rows if r['levels'])}")
    print(f"  with pattern name     : {sum(1 for r in text_rows if r['patterns'])}")
    print(f"\nPattern mentions:")
    for p, c in pattern_counts.most_common():
        print(f"  {p:<18} {c}")
    print(f"\nVision worklist (photos to extract) : {len(vision_rows)}")
    print(f"\nSaved:\n  {OUT_TXT}\n  {OUT_VIS}")


if __name__ == "__main__":
    main()
