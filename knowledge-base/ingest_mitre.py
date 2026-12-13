#!/usr/bin/env python3
"""Nạp kỹ thuật MITRE ATT&CK Enterprise (nền Windows) vào collection ChromaDB `mitre_attack`.

Nguồn: STIX chính thức mitre-attack/attack-stix-data. Mỗi kỹ thuật là một bản ghi gồm
ID, tên, mã cũ (Formerly), tactic, nền tảng, mô tả và các biện pháp giảm thiểu.
ID bản ghi = technique_id, nên chạy lại chỉ cập nhật chứ không nhân đôi.

Metadata `former_ids` giúp node "Enrichment TI" quy đổi mã đã bị thu hồi,
ví dụ T1070.001 -> T1685.005 trong ATT&CK v19.

Chỉ dùng thư viện chuẩn. Cách chạy:
    python3 ingest_mitre.py --chroma http://localhost:8000 --ollama http://<IP_OLLAMA>:11434
"""
import argparse
import json
import urllib.request

STIX_URL = ("https://raw.githubusercontent.com/mitre-attack/attack-stix-data/"
            "master/enterprise-attack/enterprise-attack.json")
EMBED_MODEL = "nomic-embed-text-v2-moe:latest"   # PHẢI trùng model dùng khi truy vấn
MAX_CHARS = 1850
BATCH = 16


def http(url, body=None, method=None, timeout=120):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method or ("POST" if data else "GET"),
                                 headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=timeout) as r:
        raw = r.read()
    return json.loads(raw) if raw else {}


def ext_id(obj):
    for ref in obj.get("external_references", []):
        if ref.get("source_name") == "mitre-attack":
            return ref.get("external_id")
    return None


def build_records(bundle):
    objs = {o["id"]: o for o in bundle["objects"]}
    live = lambda o: not o.get("revoked") and not o.get("x_mitre_deprecated")

    former, mitigations = {}, {}
    for o in bundle["objects"]:
        if o["type"] != "relationship":
            continue
        src, tgt = objs.get(o["source_ref"]), objs.get(o["target_ref"])
        if not src or not tgt:
            continue
        if o["relationship_type"] == "revoked-by" and src["type"] == "attack-pattern":
            former.setdefault(o["target_ref"], []).append(ext_id(src))
        elif o["relationship_type"] == "mitigates" and src["type"] == "course-of-action" and live(src):
            mitigations.setdefault(o["target_ref"], []).append(src["name"])

    records = []
    for o in bundle["objects"]:
        if o["type"] != "attack-pattern" or not live(o):
            continue
        if "Windows" not in o.get("x_mitre_platforms", []):
            continue
        tid = ext_id(o)
        tactics = ", ".join(p["phase_name"] for p in o.get("kill_chain_phases", []))
        olds = ", ".join(sorted(x for x in former.get(o["id"], []) if x))
        mits = mitigations.get(o["id"], [])
        lines = [f"{tid} - {o['name']}"]
        if olds:
            lines.append(f"Formerly: {olds}")
        lines += [f"Tactics: {tactics}", f"Platforms: {', '.join(o.get('x_mitre_platforms', []))}",
                  f"Description: {o.get('description', '').strip()}"]
        if o.get("x_mitre_detection"):
            lines.append(f"Detection: {o['x_mitre_detection'].strip()}")
        lines.append("Mitigations: " + ("; ".join(sorted(set(mits))) if mits else
                     "MITRE ATT&CK lists no preventive mitigation for this technique; "
                     "rely on detection and response."))
        doc = "\n".join(lines)
        if len(doc) > MAX_CHARS:
            doc = doc[:MAX_CHARS].rsplit(" ", 1)[0] + " ..."
        records.append({"id": tid, "document": doc,
                        "metadata": {"technique_id": tid, "former_ids": olds, "name": o["name"],
                                     "tactics": tactics, "source": "MITRE ATT&CK Enterprise"}})
    return records


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--chroma", default="http://localhost:8000")
    ap.add_argument("--ollama", required=True)
    ap.add_argument("--collection", default="mitre_attack")
    a = ap.parse_args()

    print("Tải STIX ...")
    bundle = http(STIX_URL, timeout=600)
    records = build_records(bundle)
    print(f"{len(records)} kỹ thuật nền Windows")

    base = f"{a.chroma}/api/v2/tenants/default_tenant/databases/default_database"
    col = http(f"{base}/collections", {"name": a.collection, "get_or_create": True,
                                        "metadata": {"hnsw:space": "cosine"}})
    for i in range(0, len(records), BATCH):
        chunk = records[i:i + BATCH]
        emb = http(f"{a.ollama}/api/embed",
                   {"model": EMBED_MODEL, "input": [r["document"] for r in chunk]})["embeddings"]
        http(f"{base}/collections/{col['id']}/upsert", {
            "ids": [r["id"] for r in chunk],
            "embeddings": emb,
            "documents": [r["document"] for r in chunk],
            "metadatas": [r["metadata"] for r in chunk],
        })
        print(f"  {min(i + BATCH, len(records))}/{len(records)}")
    print("Xong.")


if __name__ == "__main__":
    main()
