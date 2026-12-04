# Ranking parity harness

This is plain Python 3.9+ and needs only `requests`. Each engine sits behind a small adapter
that takes one logged query and returns `(ids, total, latency_ms)`, so one harness handles any
pair of engines.

## Query set format (`queries.jsonl`)

```json
{"qid": "q001", "text": "wireless headphones", "filters": {"category": "audio"}, "size": 10, "weight": 412}
{"qid": "q002", "text": "ERR_CONN_RESET", "filters": {}, "size": 10, "weight": 3}
```

`weight` is the query's frequency in the logs. Report the metrics both unweighted and weighted.

Optional `judgments.jsonl` (graded 0–3):
```json
{"qid": "q001", "doc_id": "sku-123", "grade": 3}
```

## Adapters

```python
import time, requests

class ElasticLike:
    """Elasticsearch, OpenSearch, or any _search-compatible endpoint."""
    def __init__(self, base_url, index, headers=None, fields=("title^3", "body")):
        self.url = f"{base_url.rstrip('/')}/{index}/_search"
        self.headers = {"Content-Type": "application/json", **(headers or {})}
        self.fields = list(fields)

    def search(self, q):
        body = {
            "size": q.get("size", 10), "_source": False, "track_total_hits": True,
            "query": {"bool": {
                "must": {"multi_match": {"query": q["text"], "fields": self.fields}},
                "filter": [{"term": {k: v}} for k, v in q.get("filters", {}).items()],
            }},
        }
        t = time.perf_counter()
        r = requests.post(self.url, json=body, headers=self.headers, timeout=30)
        ms = (time.perf_counter() - t) * 1000
        r.raise_for_status()
        hits = r.json()["hits"]
        return [h["_id"] for h in hits["hits"]], hits["total"]["value"], ms

class Solr:
    def __init__(self, base_url, collection, headers=None, qf="title^3 body", mm="2<75%"):
        self.url = f"{base_url.rstrip('/')}/{collection}/select"
        self.headers = headers or {}
        self.qf, self.mm = qf, mm

    def search(self, q):
        params = [("q", q["text"]), ("defType", "edismax"), ("qf", self.qf), ("mm", self.mm),
                  ("fl", "id"), ("rows", q.get("size", 10)), ("wt", "json")]
        params += [("fq", f'{k}:"{v}"') for k, v in q.get("filters", {}).items()]
        t = time.perf_counter()
        r = requests.get(self.url, params=params, headers=self.headers, timeout=30)
        ms = (time.perf_counter() - t) * 1000
        r.raise_for_status()
        resp = r.json()["response"]
        return [d["id"] for d in resp["docs"]], resp["numFound"], ms
```

Replace the query body with the **real** query your application sends. Copy it from the code or
the logs. A parity test that uses a different query than production proves nothing.

## Metrics

```python
import math

def overlap_at_k(a, b, k=10):
    return len(set(a[:k]) & set(b[:k])) / k if k else 0.0

def rbo(a, b, p=0.9, k=10):
    """Extrapolated rank-biased overlap (Webber et al. 2010) of two top-k lists."""
    a, b = a[:k], b[:k]
    depth = min(len(a), len(b))
    if depth == 0:
        return 1.0 if not a and not b else 0.0
    seen_a, seen_b, overlap, score = set(), set(), 0, 0.0
    for d in range(1, depth + 1):
        x, y = a[d - 1], b[d - 1]
        if x == y:
            overlap += 1
        else:
            overlap += (x in seen_b) + (y in seen_a)
        seen_a.add(x); seen_b.add(y)
        score += (overlap / d) * p ** d
    return (1 - p) / p * score + (overlap / depth) * p ** depth

def ndcg_at_k(ids, grades, k=10):
    """grades: {doc_id: 0..3} for one query."""
    dcg = sum((2 ** grades.get(d, 0) - 1) / math.log2(i + 2) for i, d in enumerate(ids[:k]))
    ideal = sorted(grades.values(), reverse=True)[:k]
    idcg = sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(ideal))
    return dcg / idcg if idcg else None
```

`rbo()` returns 1.0 for identical lists and 0.0 for disjoint ones, and weighs the top
positions most.

## Runner

```python
import json, statistics, sys

def run(source, target, queries_path, judgments_path=None, out_path="parity.jsonl"):
    queries = [json.loads(l) for l in open(queries_path)]
    judg = {}
    if judgments_path:
        for l in open(judgments_path):
            j = json.loads(l)
            judg.setdefault(j["qid"], {})[j["doc_id"]] = j["grade"]
    rows = []
    with open(out_path, "w") as out:
        for q in queries:
            try:
                a, ta, la = source.search(q)
                b, tb, lb = target.search(q)
            except Exception as e:                       # keep going; report failures
                rows.append({"qid": q["qid"], "error": str(e)}); continue
            row = {
                "qid": q["qid"], "text": q["text"], "weight": q.get("weight", 1),
                "overlap10": overlap_at_k(a, b), "rbo10": rbo(a, b),
                "top1": bool(a and b and a[0] == b[0]),
                "hits_ratio": (tb / ta) if ta else (1.0 if tb == 0 else float("inf")),
                "lat_src": la, "lat_tgt": lb, "src": a, "tgt": b,
            }
            if q["qid"] in judg:
                row["ndcg_src"] = ndcg_at_k(a, judg[q["qid"]])
                row["ndcg_tgt"] = ndcg_at_k(b, judg[q["qid"]])
            rows.append(row); out.write(json.dumps(row) + "\n")
    report(rows)
    return rows

def p95(xs):
    xs = sorted(xs); return xs[int(0.95 * (len(xs) - 1))] if xs else None

def report(rows):
    ok = [r for r in rows if "error" not in r]
    errs = len(rows) - len(ok)
    w = sum(r["weight"] for r in ok) or 1
    print(f"queries: {len(rows)}  errors: {errs}")
    print(f"mean RBO@10: {statistics.mean(r['rbo10'] for r in ok):.3f}   "
          f"weighted: {sum(r['rbo10'] * r['weight'] for r in ok) / w:.3f}")
    print(f"mean overlap@10: {statistics.mean(r['overlap10'] for r in ok):.3f}")
    print(f"top-1 match: {sum(r['top1'] for r in ok) / len(ok):.1%}")
    within = sum(0.8 <= r["hits_ratio"] <= 1.25 for r in ok) / len(ok)
    print(f"hit-count ratio within 0.8-1.25: {within:.1%}")
    judged = [r for r in ok if r.get("ndcg_src") is not None]
    if judged:
        s = statistics.mean(r["ndcg_src"] for r in judged)
        t = statistics.mean(r["ndcg_tgt"] for r in judged)
        print(f"nDCG@10 source {s:.3f}  target {t:.3f}  delta {t - s:+.3f}  (n={len(judged)})")
    print(f"p95 latency ms: source {p95([r['lat_src'] for r in ok]):.0f}  "
          f"target {p95([r['lat_tgt'] for r in ok]):.0f}")
    print("\nworst 20 by RBO:")
    for r in sorted(ok, key=lambda r: r["rbo10"])[:20]:
        print(f"  {r['rbo10']:.2f}  {r['qid']}  {r['text'][:60]}")

if __name__ == "__main__":
    import os
    src = ElasticLike(os.environ["SRC_URL"], os.environ["SRC_INDEX"],
                      headers={"Authorization": os.environ.get("SRC_AUTH", "")})
    tgt = ElasticLike(os.environ["TGT_URL"], os.environ["TGT_INDEX"],
                      headers={"Authorization": os.environ.get("TGT_AUTH", "")})
    run(src, tgt, sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None)
```

Read credentials from the environment, and don't commit them. The query set and the parity
report can be committed, unless the queries contain personal data.

## Building judgments cheaply

1. Pool the union of both engines' top 10 for each judged query. You only need to grade the documents
   that either engine returned.
2. Grade the pool on a scale of 0 (irrelevant) to 3 (perfect). Use people for 50 or more queries.
   An LLM judge is fine for the rest, if you measure its agreement with the human grades on an
   overlap set and report it.
3. Keep the judgments versioned. Re-grade new documents that start appearing in the pools.
