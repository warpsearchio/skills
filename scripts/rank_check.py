#!/usr/bin/env python3
"""Where do our skills rank in skills.sh search? Standard library only.

Calls the public endpoint that `npx skills find` uses (GET https://skills.sh/api/search?q=),
and for each target query prints our best position, the skill at that position, and the top
competitor. It appends one row per query to a CSV so results can be compared week by week.

    python3 scripts/rank_check.py                 # default queries, writes rank-history.csv
    python3 scripts/rank_check.py "site search"   # ad-hoc queries
"""
import csv
import datetime as dt
import json
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

OWNER = "warpsearchio"
ENDPOINT = "https://skills.sh/api/search?q="
OUT = Path(__file__).resolve().parent.parent / "rank-history.csv"
QUERIES = [
    "full text search", "full-text search", "search", "add search", "keyword search", "bm25",
    "postgres full text search", "sqlite fts", "site search", "docs search", "website search",
    "search box", "hybrid search", "semantic search", "vector search", "rrf", "rag retrieval",
    "rag", "search migration", "elasticsearch migration", "opensearch migration",
    "solr migration", "solr", "algolia", "elasticsearch", "opensearch", "search relevance",
    "search engine", "warpsearch", "search api",
]


def search(q):
    req = urllib.request.Request(ENDPOINT + urllib.parse.quote(q),
                                 headers={"User-Agent": "skills-rank-check"})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    # The response lists skills under "skills"; fall back to a bare list.
    return data.get("skills", data) if isinstance(data, dict) else data


def skill_id(s):
    src = s.get("source") or s.get("topSource") or s.get("id", "")
    return f"{src}/{s.get('name') or s.get('skillId', '')}".strip("/")


def main():
    queries = sys.argv[1:] or QUERIES
    today = dt.date.today().isoformat()
    new_file = not OUT.exists()
    with OUT.open("a", newline="") as f:
        w = csv.writer(f)
        if new_file:
            w.writerow(["date", "query", "results", "our_rank", "our_skill", "top_skill", "top_installs"])
        print(f"{'query':32} {'n':>4} {'ours':>5}  ours / top")
        for q in queries:
            try:
                res = search(q)
            except Exception as e:  # keep going, record the failure
                print(f"{q:32} error: {e}")
                w.writerow([today, q, "error", "", "", "", ""])
                continue
            ours = next(((i + 1, s) for i, s in enumerate(res) if OWNER in skill_id(s)), (None, None))
            top = res[0] if res else {}
            w.writerow([today, q, len(res), ours[0] or "", skill_id(ours[1]) if ours[1] else "",
                        skill_id(top) if top else "", top.get("installs", "")])
            print(f"{q:32} {len(res):>4} {ours[0] or '-':>5}  "
                  f"{skill_id(ours[1]) if ours[1] else '-'} / {skill_id(top) if top else '-'}")
            time.sleep(0.5)  # be polite


if __name__ == "__main__":
    main()
