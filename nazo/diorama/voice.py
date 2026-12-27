# voice.py — 台本 JSON から声を作り、実際の長さで時間割（data/<名前>_tl.json）と字幕（SRT）を作る。 python3 nazo/diorama/voice.py berlin
import json, os, sys, wave
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); os.chdir(R); sys.path[:0] = ["src", "nazo", "tools"]; n = sys.argv[1]; S = json.load(open(f"nazo/diorama/{n}.json")); B = f"build_dio/{n}"; os.makedirs(B, exist_ok=True)
import render, moso3d
render.TIGHT = True; render.set_voice(**S["voice"]); t = S["head"]; T = []
for l in S["lines"]:
    y = l.get("yomi", l["say"]); render._YOMI[l["say"]] = y; w = f"{B}/{l['id']}.wav"; render.tts(l["say"], w); print(l["id"], render.syn().create_audio_query(y, style_id=S["voice"]["style"]).kana); v = moso3d.voiced_len(w); d = max(l.get("min", S["min"]), v + l.get("gap", S["gap"])); T.append(dict(id=l["id"], t0=round(t, 3), voice=round(v, 3), t1=round(t + d, 3))); t += d
tot = round(t + S["tail"] - S["gap"], 2); tot = round(tot * 30) / 30; json.dump(dict(total=tot, lines=T), open(f"nazo/diorama/data/{n}_tl.json", "w"), indent=1); f = lambda x: "%02d:%02d:%02d,%03d" % (x // 3600, x // 60 % 60, x % 60, round(x % 1 * 1000) % 1000)
open(f"{B}/{n}.srt", "w").write("\n".join(f"{i + 1}\n{f(a['t0'])} --> {f(a['t0'] + a['voice'] + .2)}\n{l['say']}\n" for i, (a, l) in enumerate(zip(T, S["lines"])))); print("全体", tot, [(a["id"], a["t0"], a["voice"]) for a in T])
