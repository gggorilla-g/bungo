# voice.py — 台本 JSON から声を作り、実際の長さで時間割（data/<名前>_tl.json）と字幕（SRT）を作る。 python3 nazo/diorama/voice.py berlin
import json, os, sys, wave
R = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."); os.chdir(R); sys.path[:0] = ["src", "nazo", "tools"]; n = sys.argv[1]; KEEP = "keep" in sys.argv; S = json.load(open(f"nazo/diorama/{n}.json")); B = f"build_dio/{n}"; os.makedirs(B, exist_ok=True)
import render, moso3d
EN = S["voice"].get("engine") == "kokoro"; render.TIGHT = True
if EN: from kokoro_onnx import Kokoro; import soundfile as sf; KK = Kokoro("vv_assets/kokoro/kokoro-v1.0.onnx", "vv_assets/kokoro/voices-v1.0.bin"); LG = "en-gb" if S["voice"]["speaker"][0] == "b" else "en-us"
else: render.set_voice(**S["voice"])
t = S["head"]; T = []
for l in S["lines"]:
    w = f"{B}/{l['id']}.wav"; st = S["voice"].get("style")
    if EN: pm = KK.tokenizer.phonemize(l.get("yomi", l["say"]), LG); f = l.get("phfix"); assert not f or f[0] in pm, pm; pm = pm.replace(*f) if f else pm; x, r_ = KK.create(pm, voice=S["voice"]["speaker"], speed=l.get("speed", S["voice"]["speed"]), lang=LG, is_phonemes=True); x = x[max(0, int((abs(x) > .01).argmax()) - 480):]; sf.write(w, x, r_, subtype="PCM_16"); print(l["id"], pm)
    elif "kana" in l:  # 読みとアクセントを人が決めた仮名で読む（自動の読みに任せない）
        q = render.syn().create_audio_query_from_kana(l["kana"], style_id=st); q.speed_scale, q.pitch_scale, q.intonation_scale, q.pre_phoneme_length, q.post_phoneme_length = l.get("speed", render.SPEED), l.get("pitch", render.PITCH), l.get("intonation", render.INTONATION), .03, .03
        if hasattr(q, "pause_length_scale"): q.pause_length_scale = .3
        open(w, "wb").write(render.syn().synthesis(q, style_id=st)); print(l["id"], l["say"], "→", l["kana"])
    else: y = l.get("yomi", l["say"]); render._YOMI[l["say"]] = y; render.tts(l["say"], w); print(l["id"], render.syn().create_audio_query(y, style_id=st).kana)
    v = moso3d.voiced_len(w); d = max(l.get("min", S["min"]), v + l.get("gap", S["gap"])); T.append(dict(id=l["id"], t0=round(t, 3), voice=round(v, 3), t1=round(t + d, 3))); t += d
if KEEP: O = json.load(open(f"nazo/diorama/data/{n}_tl.json"))["lines"]; [print(a['id'], '枠', round(b['t0'] - a['t0'], 2), '前', a['voice'], '今', c['voice']) for a, b, c in zip(O, O[1:] + [dict(t0=1e9)], T)]; sys.exit()
tot = round(t + S["tail"] - S["gap"], 2); tot = round(tot * 30) / 30; json.dump(dict(total=tot, lines=T), open(f"nazo/diorama/data/{n}_tl.json", "w"), indent=1); f = lambda x: "%02d:%02d:%02d,%03d" % (x // 3600, x // 60 % 60, x % 60, round(x % 1 * 1000) % 1000)
open(f"{B}/{n}.srt", "w").write("\n".join(f"{i + 1}\n{f(a['t0'])} --> {f(a['t0'] + a['voice'] + .2)}\n{l['say']}\n" for i, (a, l) in enumerate(zip(T, S["lines"])))); print("全体", tot, [(a["id"], a["t0"], a["voice"]) for a in T])
