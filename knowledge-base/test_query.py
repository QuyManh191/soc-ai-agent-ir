#!/usr/bin/env python3
"""Thử truy vấn ngữ nghĩa một collection, in top-k cùng khoảng cách cosine.

    python3 test_query.py --ollama http://<IP_OLLAMA>:11434 "T1547.001 Registry Run Keys"
    python3 test_query.py --ollama http://<IP_OLLAMA>:11434 -c soc_playbooks "containment malware"
"""
import argparse
import json
import urllib.request

EMBED_MODEL = "nomic-embed-text-v2-moe:latest"


def http(url, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method="POST" if data else "GET",
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=120) as r:
        return json.loads(r.read())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--chroma", default="http://localhost:8000")
    ap.add_argument("--ollama", required=True)
    ap.add_argument("-c", "--collection", default="mitre_attack")
    ap.add_argument("-k", type=int, default=3)
    a = ap.parse_args()

    base = f"{a.chroma}/api/v2/tenants/default_tenant/databases/default_database"
    col = http(f"{base}/collections/{a.collection}")
    emb = http(f"{a.ollama}/api/embed", {"model": EMBED_MODEL, "input": [a.query]})["embeddings"]
    r = http(f"{base}/collections/{col['id']}/query",
             {"query_embeddings": emb, "n_results": a.k, "include": ["documents", "metadatas", "distances"]})
    for rank, (i, d, m, doc) in enumerate(zip(r["ids"][0], r["distances"][0], r["metadatas"][0],
                                              r["documents"][0]), 1):
        label = m.get("technique_id") or m.get("source_name") or i
        print(f"{rank}. {label}  distance={d:.3f}\n   {doc[:160]!r}")


if __name__ == "__main__":
    main()
