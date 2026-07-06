#!/usr/bin/env python3
"""
WordSpark outreach collector — reads PUBLIC Reddit posts via the official API.
Read-only. Never posts, never DMs. Output: outreach/raw/YYYY-MM-DD.json (+ rules dump weekly).

Setup: see SETUP.md. Requires: pip3 install requests
Credentials: outreach/collector/.env  (REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET) — never share/commit.
"""

import json
import os
import sys
import time
import datetime
import pathlib

import requests

# ---------------------------------------------------------------- config ----
SUBREDDITS = [
    "WritingWithAI", "selfpublish", "fantasywriters", "scifiwriting",
    "worldbuilding", "writing", "writers", "nanowrimo", "KeepWriting",
    "writingadvice",
]

QUERIES = [
    '"keep track of characters"', '"track my characters"', '"character database"',
    '"story bible"', '"series bible"',
    '"scrivener alternative"', '"novel writing software"', '"writing software"',
    '"worldbuilding software"', '"worldbuilding tool"', '"timeline software"',
    '"organize my notes"', '"organize my worldbuilding"',
    '"continuity error"', '"plot hole"', '"lost track of"', '"contradicted myself"',
    '"too many characters"',
    '"AI tool that doesn\'t write"', '"AI without writing"',
]

DAYS_BACK = 7          # ignore posts older than this
LIMIT_PER_QUERY = 25
USER_AGENT = "macos:wordspark-outreach-scanner:v1.0 (by /u/Vulgoth_t_Destroyer)"
OUT_DIR = pathlib.Path(__file__).resolve().parent.parent / "raw"
# -----------------------------------------------------------------------------


def load_env():
    env_path = pathlib.Path(__file__).resolve().parent / ".env"
    if env_path.exists():
        for line in env_path.read_text().splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())
    cid, sec = os.environ.get("REDDIT_CLIENT_ID"), os.environ.get("REDDIT_CLIENT_SECRET")
    if not cid or not sec:
        sys.exit("Missing REDDIT_CLIENT_ID / REDDIT_CLIENT_SECRET — see SETUP.md")
    return cid, sec


def get_token(cid, sec):
    r = requests.post(
        "https://www.reddit.com/api/v1/access_token",
        auth=(cid, sec),
        data={"grant_type": "client_credentials"},
        headers={"User-Agent": USER_AGENT},
        timeout=30,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def api_get(token, path, params=None):
    r = requests.get(
        f"https://oauth.reddit.com{path}",
        headers={"Authorization": f"bearer {token}", "User-Agent": USER_AGENT},
        params=params or {},
        timeout=30,
    )
    if r.status_code == 429:
        time.sleep(10)
        return api_get(token, path, params)
    r.raise_for_status()
    return r.json()


def collect(token):
    cutoff = time.time() - DAYS_BACK * 86400
    seen, posts = set(), []
    for sub in SUBREDDITS:
        for q in QUERIES:
            try:
                data = api_get(token, f"/r/{sub}/search", {
                    "q": q, "restrict_sr": 1, "sort": "new",
                    "t": "week", "limit": LIMIT_PER_QUERY, "type": "link",
                })
            except requests.HTTPError as e:
                print(f"  skip r/{sub} q={q}: {e}", file=sys.stderr)
                continue
            for child in data.get("data", {}).get("children", []):
                d = child["data"]
                if d["id"] in seen or d.get("created_utc", 0) < cutoff:
                    continue
                seen.add(d["id"])
                posts.append({
                    "id": d["id"],
                    "subreddit": d["subreddit"],
                    "title": d.get("title", ""),
                    "selftext": d.get("selftext", "")[:4000],
                    "author": d.get("author", ""),
                    "url": "https://www.reddit.com" + d.get("permalink", ""),
                    "created_utc": d.get("created_utc"),
                    "num_comments": d.get("num_comments"),
                    "score": d.get("score"),
                    "matched_query": q,
                })
            time.sleep(1.1)  # stay polite, well under rate limits
    return posts


def collect_rules(token):
    rules = {}
    for sub in SUBREDDITS:
        try:
            data = api_get(token, f"/r/{sub}/about/rules")
            rules[sub] = [
                {"short_name": r.get("short_name"), "description": r.get("description", "")[:1000]}
                for r in data.get("rules", [])
            ]
        except requests.HTTPError as e:
            rules[sub] = [{"error": str(e)}]
        time.sleep(1.1)
    return rules


def main():
    cid, sec = load_env()
    token = get_token(cid, sec)
    today = datetime.date.today().isoformat()
    OUT_DIR.mkdir(parents=True, exist_ok=True)

    posts = collect(token)
    out = OUT_DIR / f"{today}.json"
    out.write_text(json.dumps(
        {"collected_at": datetime.datetime.now().isoformat(),
         "days_back": DAYS_BACK, "post_count": len(posts), "posts": posts},
        indent=2))
    print(f"{len(posts)} candidate posts -> {out}")

    # rules dump: weekly (Mondays) or if missing
    rules_files = sorted(OUT_DIR.glob("rules-*.json"))
    if datetime.date.today().weekday() == 0 or not rules_files:
        rout = OUT_DIR / f"rules-{today}.json"
        rout.write_text(json.dumps(collect_rules(token), indent=2))
        print(f"rules dump -> {rout}")


if __name__ == "__main__":
    main()
