"""
Parse the Trade Team Telegram HTML export into structured records.

Output: scanner-training/parsed/messages.csv
Columns: msg_id, ts_utc, ts_local, author, text, photo, reply_to
"""
import os, re, csv, sys
from bs4 import BeautifulSoup
from datetime import datetime

EXPORT_DIR = r"E:/TRADE TEam CHAT"
OUT_DIR    = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "parsed")
OUT_DIR    = os.path.abspath(OUT_DIR)
os.makedirs(OUT_DIR, exist_ok=True)
OUT_CSV    = os.path.join(OUT_DIR, "messages.csv")

import glob
HTML_FILES = sorted(
    [os.path.basename(p) for p in glob.glob(os.path.join(EXPORT_DIR, "messages*.html"))],
    key=lambda n: int(re.search(r"messages(\d*)", n).group(1) or "1"),
)

# Telegram timestamp format: "10.11.2022 09:35:31 UTC+05:30"
TS_RE = re.compile(r"(\d{2})\.(\d{2})\.(\d{4})\s+(\d{2}):(\d{2}):(\d{2})")


def parse_ts(title):
    m = TS_RE.search(title or "")
    if not m: return None
    d, mo, y, h, mi, s = map(int, m.groups())
    return datetime(y, mo, d, h, mi, s)


def parse_file(path, last_author):
    """Yield message dicts. Carries last_author across consecutive (joined) messages."""
    with open(path, "r", encoding="utf-8") as f:
        soup = BeautifulSoup(f, "html.parser")

    for msg in soup.select("div.message"):
        if "service" in msg.get("class", []):
            continue

        mid = msg.get("id", "")
        date_div = msg.select_one("div.pull_right.date.details")
        ts = parse_ts(date_div.get("title", "")) if date_div else None

        from_div = msg.select_one("div.from_name")
        if from_div:
            last_author = from_div.get_text(strip=True)
        author = last_author

        text_div = msg.select_one("div.text")
        text = text_div.get_text("\n", strip=True) if text_div else ""

        photo_a = msg.select_one("a.photo_wrap")
        photo   = photo_a.get("href", "") if photo_a else ""

        reply = msg.select_one("div.reply_to")
        reply_to = ""
        if reply:
            a = reply.select_one("a")
            if a: reply_to = a.get("href", "").lstrip("#")

        if not text and not photo:
            continue

        yield {
            "msg_id":   mid,
            "ts":       ts.isoformat() if ts else "",
            "author":   author,
            "text":     text,
            "photo":    photo,
            "reply_to": reply_to,
        }, last_author


def main():
    rows = []
    last_author = ""
    for hf in HTML_FILES:
        path = os.path.join(EXPORT_DIR, hf)
        if not os.path.exists(path):
            print(f"  skip (missing): {hf}")
            continue
        n_before = len(rows)
        for rec, last_author in parse_file(path, last_author):
            rows.append(rec)
        print(f"  {hf}: +{len(rows) - n_before} messages")

    with open(OUT_CSV, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["msg_id","ts","author","text","photo","reply_to"])
        w.writeheader()
        w.writerows(rows)

    print(f"\nTotal messages : {len(rows)}")
    print(f"  with photos  : {sum(1 for r in rows if r['photo'])}")
    print(f"  with text    : {sum(1 for r in rows if r['text'])}")
    print(f"  text+photo   : {sum(1 for r in rows if r['photo'] and r['text'])}")
    if rows:
        print(f"  date range   : {min(r['ts'] for r in rows if r['ts'])}  ->  {max(r['ts'] for r in rows if r['ts'])}")
    print(f"\nSaved -> {OUT_CSV}")


if __name__ == "__main__":
    main()
