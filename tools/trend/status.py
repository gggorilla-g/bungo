# status.py — 作る係の今の状況を一覧にする（持ち主 12/1「今何を作ってるのか、なに待ちなのかがわからない」）
#   python3 tools/trend/status.py   → OK待ち・作り中・OK済みで未投稿・止めたもの（今日）を短く出す
import json, os, re, datetime
os.chdir(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
def lines(p):
    return [l.rstrip("\n") for l in open(p, encoding="utf-8")] if os.path.exists(p) else []
ok = {l.split()[0] for l in lines("nazo/trend/ok.txt") if l.strip()}
hold = {l.split()[0] for l in lines("nazo/trend/hold.txt") if l.strip()}
ledger = "\n".join(lines("docs/video-ledger.md"))
def uploaded(i): return re.search(rf"\b{re.escape(i)}\s*(→|->)", ledger) is not None or f"upload: {i}" in ledger
def title(kit):
    try: return open(kit, encoding="utf-8").read().split("【タイトル】")[1].strip().splitlines()[0]
    except Exception: return ""
wait, okd = {}, []
for l in lines("nazo/trend/queue.jsonl"):
    try: r = json.loads(l)
    except Exception: continue
    i = r["id"]; base = re.sub(r"_(ja|en)$", "", i)
    if i in hold or uploaded(i): continue
    if i in ok: okd.append(i); continue
    w = wait.setdefault(base, {"langs": [], "shown": r.get("shown", ""), "title": "", "long": r.get("long", False)})
    w["langs"].append(r.get("lang", "")); w["title"] = w["title"] or (title(r.get("kit", "")) if r.get("lang") == "ja" else "")
making = []
for l in lines("docs/trend/backlog.md"):
    m = re.search(r"作り中（([^）]*)）", l)
    if m: making.append((m.group(1), l.split("|")[2].strip()[:40] if l.count("|") > 3 else l[:40]))
today = datetime.date.today().isoformat()
print(f"作る係の状況（{datetime.datetime.now().strftime('%m/%d %H:%M')} 時点）")
print(f"\n■ OK待ち {len(wait)}本（このチャットか、見本が届いたチャットに「◯◯ アップしていい」と返すと上がる）")
for b, w in wait.items():
    print(f"- {b}{'（長尺）' if w['long'] else ''}：{w['title'] or '(題名なし)'}　[{'・'.join(w['langs'])}]　見本 {w['shown']}")
print(f"\n■ 作り中 {len(making)}本")
for when, what in making: print(f"- {what}（{when}）")
if okd: print(f"\n■ OK済み・まだ上がっていない：{'、'.join(okd)}（次の作る係の回で上がる）")
