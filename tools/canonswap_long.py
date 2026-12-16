# canonswap_long.py — canonswap1（1周ごとに玉と楽器が入れかわるカノン）の横長・作業用／睡眠用の長尺
#   コメント 12/16「これの長尺バージョン欲しいです」（GM5FrudCH14）。長尺は横 1920×1080・頭にフェードイン（持ち主の決まり）
#   中身は canonswap1 の4周（51.2秒の完全ループ）を、字なし・横長で描き直して、くり返す
#   python3 tools/canonswap_long.py stills ／ cycle ／ long <分>
import os, sys, subprocess
os.environ["NOTEXT"] = "1"
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
T.W, T.H = 1920, 1080
import canonswap1 as C
C.FOC *= 1.25                                                       # 横長では玉が小さく見えるので、少し寄る
BD = "build_canonswap_long"; os.makedirs(BD, exist_ok=True)
cmd = sys.argv[1] if len(sys.argv) > 1 else "stills"
if cmd == "stills": print(T.stills(C.NF, C.make_frame, f"{BD}/s", at=(0, .3, .55, .8))); sys.exit()
if cmd == "cycle": C.audio(f"{BD}/a.wav"); T.encode(C.NF, C.make_frame, f"{BD}/a.wav", f"{BD}/cycle.mp4"); print(f"{BD}/cycle.mp4"); sys.exit()
if cmd == "long":
    mins = float(sys.argv[2]) if len(sys.argv) > 2 else 60; reps = int(mins * 60 / C.DUR) + 1
    with open(f"{BD}/list.txt", "w") as f: f.write("file 'cycle.mp4'\n" * reps)
    tot = reps * C.DUR
    # 12/16：全体を crf20 で書き直すと 17GB 近くになり上げられない（1時間の前例は 0.8GB）。1周だけを同じ設定で3種類（頭フェード・ふつう・終わりフェード）
    #   作って、映像はつなぐだけ（再エンコードなし）。音は全体を1本で書き出して重ねる
    V = ["-an", "-c:v", "libx264", "-preset", "medium", "-crf", "24", "-maxrate", "4M", "-bufsize", "8M", "-g", "60", "-pix_fmt", "yuv420p"]
    for name, vf in (("v_in", "fade=t=in:st=0:d=3"), ("v_mid", "null"), ("v_out", f"fade=t=out:st={C.DUR - 4}:d=4")):
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", f"{BD}/cycle.mp4", "-vf", vf, *V, f"{BD}/{name}.mp4"], check=True)
    with open(f"{BD}/list.txt", "w") as f: f.write("file 'v_in.mp4'\n" + "file 'v_mid.mp4'\n" * (reps - 2) + "file 'v_out.mp4'\n")
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-stream_loop", str(reps - 1), "-i", f"{BD}/a.wav", "-af", f"afade=t=in:st=0:d=3,afade=t=out:st={tot - 4}:d=4,alimiter=limit=0.8:level=false",
                    "-t", str(tot), "-c:a", "aac", "-b:a", "192k", f"{BD}/a_long.m4a"], check=True)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", f"{BD}/list.txt", "-i", f"{BD}/a_long.m4a",
                    "-map", "0:v", "-map", "1:a", "-c", "copy", "-t", str(tot), "output/canonswap_long.mp4"], check=True)
    print("output/canonswap_long.mp4", round(tot / 60, 1), "分")
