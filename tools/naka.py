"""中の人コント（雑学・3D）：2人の声 → 時間割 → 絵（nazo/kaizo/scene_naka.html）→ 効果音・BGM → output/<ID>.mp4
使い方: python3 tools/naka.py voice|stills|frames|audio|mux|all <ID> [stills の秒,..]"""
import json, os, sys, subprocess, wave
import numpy as np
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); os.chdir(ROOT)
sys.path[:0] = ["src", "nazo", "tools"]
cmd, sid = sys.argv[1], sys.argv[2]; B = f"build_naka/{sid}"; os.makedirs(B, exist_ok=True)
SP = json.load(open(f"nazo/shorts/{sid}.json")); KZ = "nazo/kaizo"; FPS = 30; SR = 48000
TLP = f"{KZ}/specs/{sid}_timeline.json"

def voice():
    import render, moso3d
    render.TIGHT = True; beats = {}; EN = SP.get('engine') == 'kokoro'
    if EN: from kokoro_onnx import Kokoro; import soundfile as sf; kk = Kokoro('vv_assets/kokoro/kokoro-v1.0.onnx', 'vv_assets/kokoro/voices-v1.0.bin')
    for who, v in SP["voices"].items():
        if not EN: render.set_voice(**v)
        for l in SP["lines"]:
            if l["who"] != who: continue
            t = l.get("yomi", l["say"]); w = f"{B}/{l['id']}.wav"
            if EN: x, r_ = kk.create(t, voice=v["speaker"], speed=v["speed"], lang="en-gb" if v["speaker"][0] == "b" else "en-us"); x = x[max(0, int((abs(x) > .01).argmax()) - 480):]; sf.write(w, x, r_, subtype="PCM_16")
            else: render._YOMI[l["say"]] = t; render.tts(l["say"], w); q = render.syn().create_audio_query(t, style_id=v["style"]); print(l["id"], who, q.kana)
            with wave.open(w) as f: a = np.frombuffer(f.readframes(f.getnframes()), np.int16) / 32768; sr = f.getframerate()
            d = moso3d.voiced_len(w); h = sr // 30; env = [float(np.sqrt((a[i * h:(i + 1) * h] ** 2).mean())) for i in range(int(d * 30) + 1) if len(a[i * h:(i + 1) * h])]
            m = max(env); beats[l["id"]] = dict(voice=round(d, 3), mouth=[round(min(1, e / m * 1.3), 2) for e in env])
    t = .1; out = []
    for l in SP["lines"]:
        b = beats[l["id"]]; out.append(dict(id=l["id"], t0=round(t, 3), t1=round(t + b["voice"], 3), **b)); t += b["voice"] + l.get("gap", SP["gap"])
    total = round(t + SP["tail"], 2); json.dump({"total": total, "beats": out}, open(TLP, "w"))
    json.dump(SP, open(f"{KZ}/specs/{sid}.json", "w"), ensure_ascii=False, indent=1); print("全体", total, "秒")

def node(a): return subprocess.Popen(["node", "render.js", "--page", SP["scene"], "--spec", f"specs/{sid}.json"] + a, cwd=KZ, env=dict(os.environ, NODE_PATH="/opt/npm-tools/node_modules"))
def frames():
    n = int(round(json.load(open(TLP))["total"] * FPS)); d = os.path.abspath(f"{B}/fr"); os.makedirs(d, exist_ok=True); h = n // 2
    if any([p.wait() for p in [node(["range", "0", str(h), d]), node(["range", str(h), str(n), d])]]): sys.exit("コマの書き出しに失敗")

if cmd in ("voice", "all"): voice()
if cmd == "stills": sys.exit(node(["stills", sys.argv[3], os.path.abspath(f"{B}/st")]).wait())
if cmd in ("frames", "all"): frames()
if cmd in ("audio", "mux", "all"):
    import naka_audio; naka_audio.make(SP, json.load(open(TLP)), B)
if cmd in ("mux", "all"):
    T = json.load(open(TLP))["total"]; out = f"output/{sid}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "30", "-i", f"{B}/fr/f%04d.jpg", "-i", f"{B}/mix.wav", "-vf", "scale=1080:1920:in_range=full:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:v", "libx264", "-preset", "slow", "-crf", "17", "-af", f"volume={SP.get('gain', 7.6)}dB,alimiter=limit=.84:level=false:attack=3:release=60,aresample=48000", "-c:a", "aac", "-b:a", "192k", "-t", str(T), "-movflags", "+faststart", out], check=True); print(out)
