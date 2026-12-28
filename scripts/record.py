"""His hackathon record, as T-minus publishes it. The card and the README both read it."""

import json
import re
import time
import urllib.error
import urllib.request

URL = "https://zrfysbconahvqxlonauo.supabase.co/rest/v1/rpc/public_record"
# the public (anon) key: it can only read the record that is already on the website
KEY = "eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJpc3MiOiJzdXBhYmFzZSIsInJlZiI6InpyZnlzYmNvbmFodnF4bG9uYXVvIiwicm9sZSI6ImFub24iLCJpYXQiOjE3OTU5NTA5ODUsImV4cCI6MjExMTUyNjk4NX0.-k7y4J6g50jfne-a91XSofAf-EuhMH0Wwzx8Exli_hQ"

PLACE = re.compile(r"^(\d+)(st|nd|rd|th) place")


def fetch_record() -> list[dict]:
    req = urllib.request.Request(
        URL,
        data=b"{}",
        headers={"apikey": KEY, "Content-Type": "application/json", "User-Agent": "profile-card"},
    )
    for wait in (5, 20, None):
        try:
            with urllib.request.urlopen(req, timeout=30) as res:
                record = json.load(res)
            break
        except urllib.error.HTTPError as err:
            # the free database answers 5xx for the first call after a quiet spell
            if err.code < 500 or wait is None:
                raise
            time.sleep(wait)
    if not record:
        raise SystemExit("the hackathon record came back empty")
    return record


def podiums(record: list[dict]) -> list[tuple[str, dict]]:
    """Won entries with a place, best place first: [("1st", entry), ...]."""
    placed = []
    for entry in record:
        match = PLACE.match(entry["award"] or "")
        if entry["outcome"] == "won" and match:
            placed.append((int(match[1]), match[1] + match[2], entry))
    return [(label, entry) for _, label, entry in sorted(placed, key=lambda p: p[0])]
