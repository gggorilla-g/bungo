# loopify.py — 動画をループにする（最後の X 秒を、最初の X 秒へなめらかに溶かす）
#   持ち主 12/1「全部基本はループになるようにしてね」
#   しくみ：最初の X 秒を切り取り、残りの最後の X 秒と重ねて溶かす（絵も音も）。頭の側を1フレーム長く取るので、できた動画の最後のフレーム＝最初のフレーム
#   中身でループを作ってある動画（wheelpoly など）には使わない
#   python3 tools/loopify.py output/xxx1_ja.mp4 [X=1.2]   → 同じ名前で上書き（元は build_loop/ に残す）
import os, subprocess, sys, json, shutil

def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p], capture_output=True, text=True)
    return float(json.loads(r.stdout)["format"]["duration"])
def loopify(path, X=1.2):
    os.makedirs("build_loop", exist_ok=True); orig = os.path.join("build_loop", os.path.basename(path))
    shutil.copy(path, orig); D = dur(orig); off = D - 2 * X
    fc = (f"[0:v]split[a][b];[a]trim=start={X},setpts=PTS-STARTPTS[m];[b]trim=0:{X + 1 / 60:.5f},setpts=PTS-STARTPTS[h];"
          f"[m][h]xfade=transition=fade:duration={X}:offset={off:.4f},format=yuv420p[v];"
          f"[0:a]atrim=start={X},asetpts=PTS-STARTPTS[ma];[1:a]atrim=0:{X},asetpts=PTS-STARTPTS[ha];"   # 音は同じ動画を2回読む（ffmpeg 6.1 では asplit から acrossfade へつなぐと音が1つも出なかった。12/1）
          f"[ma][ha]acrossfade=d={X}:c1=tri:c2=tri[au]")
    tmp = path + ".tmp.mp4"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", orig, "-i", orig, "-filter_complex", fc, "-map", "[v]", "-map", "[au]",
                    "-c:v", "libx264", "-crf", "18", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", tmp], check=True)
    os.replace(tmp, path); print(path, "ループ", round(D, 2), "→", round(dur(path), 2), "秒")

if __name__ == "__main__":
    loopify(sys.argv[1], float(sys.argv[2]) if len(sys.argv) > 2 else 1.2)
