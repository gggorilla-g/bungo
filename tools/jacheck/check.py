# check.py — 台本（nazo/yoru/*.json など）の日本語を道具で確かめる（持ち主 11/29「日本語精査とか台本校正とかはスキル通してね」）
#   1. textlint（日本語のルール集＋表記ゆれ辞書 prh.yml）
#   2. 話し言葉の確認：1行の長さ（秒の目安）、「のだ」終わりの連続
#   3. 読み：声にする前の、かなの読み（VOICEVOX）を全行出す → 目で確かめる
#   使い方: python3 tools/jacheck/check.py nazo/yoru/yoru1.json [--yomi]
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(os.path.dirname(HERE))
def script_lines(S):
    """台本の形（yoru の chapters／moso_long の scenes）から、声にする行を (区切り番号, 文) で取り出す"""
    out = []
    if "chapters" in S:
        for ci, ch in enumerate(S["chapters"]):
            for t in ch["lines"] + ([ch["last"]] if "last" in ch else []): out.append((ci, t))
    else:
        for ci, sc in enumerate(S.get("scenes", [])):
            for ln in sc.get("lines", []):
                if ln.get("say"): out.append((ci, ln["say"]))
    return out
def run(path, yomi=False, quiet=False):
    """問題の数を返す（0 なら通過）。持ち主 11/29「常にスキルは通してね」→ 長尺の書き出しは、これを通らないと始まらない"""
    S = json.load(open(path)); lines = script_lines(S); n = 0
    tmp = os.path.join(HERE, "_script.txt"); open(tmp, "w").write("\n\n".join(t for _, t in lines) + "\n")
    r = subprocess.run([os.path.join(HERE, "node_modules/.bin/textlint"), "-c", os.path.join(HERE, ".textlintrc.json"), "-f", "unix", tmp], capture_output=True, text=True, cwd=HERE)
    out = [l for l in r.stdout.splitlines() if l.strip() and "problem" not in l]
    print(f"[textlint] {len(out)} 件"); n += len(out)
    for l in out:
        try: ln = int(l.split(":")[1]); txt = open(tmp).read().splitlines()[ln - 1]
        except Exception: txt = ""
        print("  ", l.split(":", 3)[-1].strip(), "／", txt)
    print("[話し言葉]")
    CPS = 6.0 * S.get("voice", {}).get("speed", 1.0)
    run = 0; prev = None
    for ci, t in lines:
        sec = len(t) / CPS
        if sec > 7: print(f"   長い（約{sec:.0f}秒）：{t}"); n += 1
        nd = t.rstrip("。…").endswith("のだ"); run = run + 1 if nd and prev == ci else (1 if nd else 0); prev = ci
        if run >= 4: print(f"   「のだ」終わりが{run}行つづく：{t}"); n += 1
    if yomi and "voice" in S:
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
    print("結果:", "通過" if n == 0 else f"{n} 件。直してから声にする"); return n
if __name__ == "__main__":
    sys.exit(1 if run(sys.argv[1], "--yomi" in sys.argv) else 0)
