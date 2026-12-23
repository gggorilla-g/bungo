# chordemo_script.py — 長尺「なぜ、たった3つの音で人間の感情は変わるのか？」の台本（docs/long/chord_kanjou_shijisho.txt）を読み、セリフの実測の長さとコードの構成音を確かめる
import re, sys, glob, io, wave, json, os, hashlib
import numpy as np
SRC = "docs/long/chord_kanjou_shijisho.txt"
def cells():
    s = open(SRC).read(); s = re.sub(r"(?m)^\d+\t", "", s); out = []; ch = ""
    for b in re.split(r"(?m)^(?=CHAPTER \d+|\d\d:\d\d–\d\d:\d\d)", s):
        if b.startswith("CHAPTER"): ch = b.split("\n")[0]
        m = re.match(r"(\d\d):(\d\d)–(\d\d):(\d\d)", b)
        if not m: continue
        a = int(m[1]) * 60 + int(m[2]); z = int(m[3]) * 60 + int(m[4]); g = lambda k: (re.search(rf"【{k}】\n(.*?)(?=\n【|\n⸻|\Z)", b, re.S) or [0, ""])[1].strip()
        q = re.search(r"(ずんだもん|めたん)「(.+?)」", g("セリフ")); out.append(dict(a=a, z=z, ch=ch, who={"ずんだもん": "z", "めたん": "m"}[q[1]] if q else None, line=q[2] if q else "", telop=g("テロップ"), snd=g("音響"), pic=g("映像")))
    return out
READ = {"3つ": "みっつ", "1つ": "ひとつ", "1秒間": "いちびょうかん", "440ヘルツ": "よんひゃくよんじゅうヘルツ", "2倍": "にばい", "1オクターブ上": "いちオクターブうえ", "半音4つ": "はんおん、よっつ", "半音3つ": "はんおん、みっつ", "3音": "さんおん", "三和音": "さんわおん", "4と3から3と4に": "よんとさんから、さんとよんに", "3度": "さんど", "4度": "よんど", "2度": "にど", "7度": "ななど", "1音": "いちおん", "4コード": "フォーコード", "裏側": "うらがわ", "音色": "ねいろ", "真ん中": "まんなか", "和音": "わおん", "陰り": "かげり", "広い空": "ひろいそら", "日本の": "にほんの"}
_syn = None
def say(line, who, speed=1.08, SR=48000):
    global _syn
    from scipy.signal import resample_poly
    r = line
    for a, b in sorted(READ.items(), key=lambda k: -len(k[0])): r = r.replace(a, b)
    k = hashlib.md5(f"{r}{who}{speed}".encode()).hexdigest()[:12]; os.makedirs("build_chordemo", exist_ok=True); p = f"build_chordemo/v_{k}.npz"
    if not os.path.exists(p):
        if _syn is None:
            from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
            _syn = Synthesizer(Onnxruntime.load_once(filename=sorted(glob.glob("vv_assets/**/libvoicevox_onnxruntime.so.*", recursive=True))[0]), OpenJtalk("vv_assets/open_jtalk_dic_utf_8-1.11"))
            with VoiceModelFile.open("vv_assets/0.vvm") as m: _syn.load_voice_model(m)
        sid = {"z": 3, "m": 2}[who]; q = _syn.create_audio_query(r, sid); q.speed_scale = speed; q.pre_phoneme_length = .04; q.post_phoneme_length = .08; w = wave.open(io.BytesIO(_syn.synthesis(q, sid)))
        x = resample_poly(np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768, SR, w.getframerate()).astype(np.float32); x *= .125 / (np.sqrt((x ** 2).mean()) + 1e-9); np.savez(p, x=x, kana=q.kana)
    d = np.load(p); return d["x"], str(d["kana"])
NOTE = {n: i for i, n in enumerate("C D♭ D E♭ E F G♭ G A♭ A B♭ B".split())}; NOTE["G♯"] = 8
FORM = {"": (0, 4, 7), "m": (0, 3, 7), "dim": (0, 3, 6), "aug": (0, 4, 8), "sus4": (0, 5, 7), "sus2": (0, 2, 7), "M7": (0, 4, 7, 11), "m7": (0, 3, 7, 10), "7": (0, 4, 7, 10)}
if __name__ == "__main__":
    C = cells(); print("区間", len(C), "連続", all(C[i]["z"] == C[i + 1]["a"] for i in range(len(C) - 1)), "最後", C[-1]["z"], "映像なし", [c["a"] for c in C if not c["pic"]], "音響なし", [c["a"] for c in C if not c["snd"]])
    for c in C:
        m = re.search(r"C(m7|M7|7|m|dim|aug|sus4|sus2)? / ([A-G♭♯・]+)$", c["telop"], re.M)
        if m and "・" in m[2]: got = tuple(NOTE[x] for x in m[2].split("・")); print("コード", "C" + (m[1] or ""), m[2], "正しい" if got == FORM[m[1] or ""] else ("ちがう", got))
    tot = 0; bad = []; play = ("メジャー", "マイナー", "Cm", "CM7", "C7", "Csus", "Cdim", "Caug", "演奏", "C4", "E4", "A4", "→", "余韻", "保持", "同時")
    for c in C:
        if not c["who"]: tot += 5; continue
        x, kana = say(c["line"], c["who"]); d = len(x) / 48000; listen = any(k in c["snd"] for k in play); need = d + (1.8 if listen else .5); L = max(5, need); tot += L; c["d"] = d
        if d > 4.6 or need > 5.05: bad.append((c["a"], round(d, 1), round(need, 1), c["line"]))
    print("声の合計", round(sum(c.get("d", 0) for c in C), 1), "秒。和音を1.8秒ずつ単独で聞かせると全体", round(tot / 60, 2), "分。5秒をこえる区間", len(bad))
    for b in bad: print(f"{b[0] // 60:02d}:{b[0] % 60:02d}", *b[1:])
    if "kana" in sys.argv: [print(say(c["line"], c["who"])[1], "|", c["line"]) for c in C if c["who"]]
