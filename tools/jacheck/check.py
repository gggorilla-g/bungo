# check.py — 台本（nazo/yoru/*.json など）の日本語を道具で確かめる（持ち主 11/29「日本語精査とか台本校正とかはスキル通してね」）
#   1. textlint（日本語のルール集＋表記ゆれ辞書 prh.yml）
#   2. 話し言葉の確認：1行の長さ（秒の目安）、「のだ」終わりの連続
#   3. 読み：声にする前の、かなの読み（VOICEVOX）を全行出す → 目で確かめる
#   使い方: python3 tools/jacheck/check.py nazo/yoru/yoru1.json [--yomi]
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
S = json.load(open(sys.argv[1])); lines = []
for ci, ch in enumerate(S["chapters"]):
    for t in ch["lines"] + ([ch["last"]] if "last" in ch else []): lines.append((ci, t))
tmp = os.path.join(HERE, "_script.txt"); open(tmp, "w").write("\n\n".join(t for _, t in lines) + "\n")
r = subprocess.run([os.path.join(HERE, "node_modules/.bin/textlint"), "-c", os.path.join(HERE, ".textlintrc.json"), "-f", "unix", tmp], capture_output=True, text=True, cwd=HERE)
out = [l for l in r.stdout.splitlines() if l.strip() and "problem" not in l]
print(f"[textlint] {len(out)} 件")
for l in out:
    try: ln = int(l.split(":")[1]); txt = open(tmp).read().splitlines()[ln - 1]
    except Exception: txt = ""
    print("  ", l.split(":", 3)[-1].strip(), "／", txt)
print("[話し言葉]")
CPS = 6.0 * S.get("voice", {}).get("speed", 1.0)
run = 0; prev = None
for ci, t in lines:
    sec = len(t) / CPS
    if sec > 7: print(f"   長い（約{sec:.0f}秒）：{t}")
    nd = t.rstrip("。…").endswith("のだ"); run = run + 1 if nd and prev == ci else (1 if nd else 0); prev = ci
    if run >= 4: print(f"   「のだ」終わりが{run}行つづく：{t}")
if "--yomi" in sys.argv:
    sys.path.insert(0, os.path.join(ROOT, "tools"))
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer
    A = os.path.join(ROOT, "vv_assets"); ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-1.17.3/lib/libvoicevox_onnxruntime.so.1.17.3")
    oj = OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"); syn = Synthesizer(ort, oj)
    from voicevox_core.blocking import VoiceModelFile
    with VoiceModelFile.open(f"{A}/{S['voice']['vvm']}") as m: syn.load_voice_model(m)
    rd = sorted(S.get("read", {}).items(), key=lambda kv: -len(kv[0])); print("[読み]")
    for _, t in lines:
        x = t
        for a, b in rd: x = x.replace(a, b)
        q = syn.create_audio_query(x, S["voice"]["style"]); print("  ", t, "→", "/".join("".join(m.text for m in ap.moras) for ap in q.accent_phrases))
os.remove(tmp)
