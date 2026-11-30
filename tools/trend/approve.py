#!/usr/bin/env python3
"""approve.py — 持ち主が「アップしていい」と言った動画を ok.txt に書く（日本語版・英語版の両方）
  python3 tools/trend/approve.py <id のはじめの文字> [...]   例：approve.py hexfill1  → hexfill1_ja と hexfill1_en
  順番待ち（nazo/trend/queue.jsonl）にある id のうち、はじめの文字が合うものを全部書く。そのあと release.py で上がる"""
import json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..")
Q = os.path.join(ROOT, "nazo", "trend", "queue.jsonl"); OK = os.path.join(ROOT, "nazo", "trend", "ok.txt")
rows = [json.loads(l) for l in open(Q, encoding="utf-8") if l.strip()] if os.path.exists(Q) else []
ids = [r["id"] for r in rows if any(r["id"].startswith(p) for p in sys.argv[1:])]
with open(OK, "a", encoding="utf-8") as f:
    for i in ids: f.write(i + "\n")
print("OK にした：", " ".join(ids) if ids else "（合う id が順番待ちに無い）")
