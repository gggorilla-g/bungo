# whalefall_assemble.py — whalefall の通し（約5時間50分）を、書き出した場面のループからつなぐ。映像は再エンコードせずにつなぎ、場面のさかいめ（6秒の溶かし）だけを作る
#   順番：生きている（A 生まれる → B 旅 → C 食べる → D 歌う → E 親になる → F 年をとる）→ 沈む → 深海1〜4 → もどる（大きくなった子が、自分の子と。E と同じ場面）
#   最後の「もどる」は最初の「生まれる」と同じあたたかい海なので、くり返し再生してもつながる
#   音：カノン進行の和音を低く伸ばすだけ（24秒ずつ8つ＝192秒でひとまわり）。旋律は入れない
#   python3 tools/whalefall_assemble.py → output/whalefall_full.mp4
import os, sys, subprocess
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
BD = "build_whalefall"; XF = 6; OUT = "output/whalefall_full2.mp4"
N = 13                                                           # 深海の各段階のループ回数（192秒×13）
SEGS = [("life_A", 7), ("l2_AB", 1), ("life_B", 1), ("l2_BC", 1), ("life_C", 7), ("l2_CD", 1), ("life_D", 7), ("l2_DE", 1), ("life_E", 7), ("l2_EF", 1), ("life_F", 7), ("l2_FS", 1),
        ("sink", 1), ("d2_trans0", 1), ("d2_loop1", N), ("d2_trans1", 1), ("d2_loop2", N), ("d2_trans2", 1), ("d2_loop3", N), ("d2_trans3", 1), ("d2_loop4", N),
        ("l2_RE", 1), ("life_E", 3)]   # 持ち主「全ての変化は徐々に」：場面のあいだは l2_／d2_trans（192〜384秒）で少しずつ変わる
def dur(f): return float(subprocess.check_output(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", f]))
def run(*a): subprocess.run(a, check=True)
ENC = ["-c:v", "libx264", "-crf", "22", "-preset", "veryfast", "-pix_fmt", "yuv420p", "-g", "60", "-r", "30"]
def main():
    os.makedirs(f"{BD}/asm", exist_ok=True); D = {n: dur(f"{BD}/{n}.mp4") for n, _ in SEGS}
    lines = ["ffconcat version 1.0"]; total = 0.0
    st = os.path.abspath(f"{BD}/asm/start.mp4")                  # はじまり：黒から6秒でゆっくり明るく
    if not os.path.exists(st): run("ffmpeg", "-v", "error", "-y", "-t", str(XF), "-i", f"{BD}/{SEGS[0][0]}.mp4", "-vf", f"fade=t=in:d={XF}", *ENC, st + ".tmp.mp4"); os.replace(st + ".tmp.mp4", st)
    lines += [f"file '{st}'"]; total += XF
    for i, (n, rep) in enumerate(SEGS):
        f = os.path.abspath(f"{BD}/{n}.mp4"); d = D[n]
        for r in range(rep):
            a = XF if r == 0 else 0.0; b = d - XF if (r == rep - 1 and i < len(SEGS) - 1) else d
            lines += [f"file '{f}'", f"inpoint {a:.3f}", f"outpoint {b:.3f}"]; total += b - a
        if i < len(SEGS) - 1:                                    # さかいめ：前の場面の最後6秒と、次の場面の最初6秒を溶かす
            m = SEGS[i + 1][0]; tr = os.path.abspath(f"{BD}/asm/tr_{i:02d}.mp4")
            if not os.path.exists(tr):
                run("ffmpeg", "-v", "error", "-y", "-ss", f"{d - XF:.3f}", "-t", str(XF), "-i", f, "-t", str(XF), "-i", f"{BD}/{m}.mp4",
                    "-filter_complex", f"[0:v]setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[a][b]xfade=transition=fade:duration={XF}:offset=0[v]", "-map", "[v]", *ENC, tr + ".tmp.mp4"); os.replace(tr + ".tmp.mp4", tr)
            lines += [f"file '{tr}'"]; total += XF
    open(f"{BD}/asm/list.ffconcat", "w").write("\n".join(lines) + "\n"); print("長さ", round(total / 3600, 3), "時間")
    padf = f"{BD}/asm/pad_{int(total)}.m4a"
    if not os.path.exists(padf):
        import kalimba as K                                          # 音：192秒でひとまわりする和音の持続音
        ch = [(r - 12, r, f5) for (r, t3, f5) in K.CANON]; x = K.pad(ch, 24.0, 192 * 3, .06)[int(K.SR * 192):int(K.SR * 384)]
        x = x / (np.abs(x).max() + 1e-9) * .5; import wave
        with wave.open(f"{BD}/asm/pad.wav", "wb") as w:
            w.setnchannels(2); w.setsampwidth(2); w.setframerate(K.SR); w.writeframes((np.repeat(x[:, None], 2, 1) * 32767).astype(np.int16).tobytes())
        import re as _re                                             # 192秒のくり返しなので、1周ぶんの大きさを測って、一定の音量にする（6時間の loudnorm はメモリが足りない）
        o = subprocess.run(["ffmpeg", "-nostats", "-i", f"{BD}/asm/pad.wav", "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
        I0 = float(_re.findall(r"I:\s+(-?[\d.]+) LUFS", o)[-1]); gain = -18.0 - I0
        run("ffmpeg", "-v", "error", "-y", "-stream_loop", "-1", "-i", f"{BD}/asm/pad.wav", "-t", f"{total:.3f}", "-af", f"volume={gain:.2f}dB,afade=t=in:d=8", "-c:a", "aac", "-b:a", "160k", padf + ".tmp.m4a"); os.replace(padf + ".tmp.m4a", padf)
    run("ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/asm/list.ffconcat", "-i", padf, "-map", "0:v", "-map", "1:a", "-c", "copy", "-shortest", "-movflags", "+faststart", OUT + ".tmp.mp4"); os.replace(OUT + ".tmp.mp4", OUT)
    print(OUT, round(dur(OUT) / 3600, 3), "時間")
if __name__ == "__main__": main()
