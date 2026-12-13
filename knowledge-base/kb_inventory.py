#!/usr/bin/env python3
"""Kiểm kê các collection trong ChromaDB: số đoạn theo nguồn, đoạn thiếu metadata,
đoạn trùng trong cùng nguồn và giữa các nguồn, độ dài đoạn.

    python3 kb_inventory.py --chroma http://localhost:8000 [--sample]
"""
import argparse
import json
import statistics
import urllib.request
from collections import Counter, defaultdict

REQUIRED = ("source_type", "source_name", "category", "ingested_at")


def http(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.loads(r.read())


def fetch_all(base, cid, page=500):
    docs, metas, off = [], [], 0
    while True:
        r = http(f"{base}/collections/{cid}/get",
                 {"include": ["documents", "metadatas"], "limit": page, "offset": off})
        docs += r["documents"]
        metas += r["metadatas"]
        if len(r["ids"]) < page:
            return docs, metas
        off += page


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chroma", default="http://localhost:8000")
    ap.add_argument("--sample", action="store_true", help="in đoạn đầu của mỗi nguồn")
    a = ap.parse_args()
    base = f"{a.chroma}/api/v2/tenants/default_tenant/databases/default_database"

    for col in http(f"{base}/collections"):
        docs, metas = fetch_all(base, col["id"])
        print(f"\n=== {col['name']}: {len(docs)} đoạn")
        if not docs:
            continue
        src = [(m or {}).get("source_name") or (m or {}).get("source") or "?" for m in metas]
        for name, n in Counter(src).most_common():
            print(f"  {n:5d}  {name}")
        if col["name"] != "mitre_attack":
            missing = sum(1 for m in metas if any(k not in (m or {}) for k in REQUIRED))
            print(f"  Thiếu metadata: {missing}")
        owners = defaultdict(set)
        dup_same = 0
        seen = set()
        for d, s in zip(docs, src):
            if (d, s) in seen:
                dup_same += 1
            seen.add((d, s))
            owners[d].add(s)
        dup_cross = sum(1 for o in owners.values() if len(o) > 1)
        print(f"  Trùng trong cùng nguồn: {dup_same} | trùng giữa các nguồn: {dup_cross}")
        lens = [len(d) for d in docs]
        print(f"  Độ dài: min {min(lens)}, TB {statistics.mean(lens):.0f}, max {max(lens)}")
        if a.sample:
            shown = set()
            for d, s in zip(docs, src):
                if s not in shown:
                    shown.add(s)
                    print(f"  --- {s}\n  {d[:200]!r}")


if __name__ == "__main__":
    main()
