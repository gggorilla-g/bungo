# loopmix_long.py — ループするショートを何本もつないだ長尺（横長 1920x1080・30fps）
#   持ち主 12/1「あと長尺も1つはあげたい」（1日1本）。参考の型：backlog の【長尺】O（30秒ほどの型を15本つなげた詰め合わせ、220万回／7日）
#   1本ずつ：縦のショートを真ん中に、うしろは同じ動画をぼかして暗く広げる。左上に問い（キットの題名から #… を除いたもの）、右下に「3 / 12」
#   ショートは最初のフレーム＝最後のフレームのループなので、同じものを R 回くり返しても切れ目が出ない。つなぎ目は 0.6 秒で溶かす
#   python3 tools/loopmix_long.py <id> <R> <ショートの mp4> [<ショートの mp4> ...]
#     → output/<id>.mp4（キットは nazo/manual/loopmix/<id>_upload.txt に手で書く。章立ては説明欄に）。各ショートのキットは nazo/manual/*/<名前>_upload.txt から探す
import glob, json, os, re, subprocess, sys

FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
def dur(p):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", p], capture_output=True, text=True); return float(json.loads(r.stdout)["format"]["duration"])
def title_of(mp4):
    base = os.path.basename(mp4)[:-4]
    for k in glob.glob(f"nazo/manual/*/{base}_upload.txt"):
        t = open(k, encoding="utf-8").read().split("【タイトル】")[1].strip().splitlines()[0]
        return re.sub(r"\s*#\S+", "", t).strip()
    return ""
def esc(s): return s.replace("\\", "\\\\").replace(":", "\\:").replace("'", "’").replace("%", "％")   # 半角の % は drawtext が展開の記号として読み、その行が消える（12/2 mochi の題名で観測）→ 全角にする
def part(src, out, rep, k, n, ttl):
    d = dur(src) * rep
    lines = []; cur = ""
    for ch in ttl:   # 左の問いは 12 字までで折り返す（真ん中の動画にかからないように）
        cur += ch
        if len(cur) >= 9 and ch in "、。？！ ）" or len(cur) >= 12: lines.append(cur); cur = ""
    if cur: lines.append(cur)
    draw = ",".join(f"drawtext=fontfile={FONT}:text='{esc(l)}':fontcolor=0xF0ECE6:fontsize=44:x=64:y={150 + i * 64}" for i, l in enumerate(lines[:8]))
    fc = (f"[0:v]split[a][b];[a]scale=1920:-2,crop=1920:1080,gblur=sigma=28,eq=brightness=-0.22:saturation=0.8[bg];"
          f"[b]scale=-2:1080[fg];[bg][fg]overlay=(W-w)/2:0,fps=30" + (f",{draw}" if draw else "") +
          f",drawtext=fontfile={FONT}:text='{k} / {n}':fontcolor=0xC8C4BC:fontsize=40:x=W-tw-70:y=H-110,format=yuv420p[v]")
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-stream_loop", str(rep - 1), "-i", src, "-t", f"{d:.3f}", "-filter_complex", fc, "-map", "[v]", "-map", "0:a",
                    "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", out], check=True)
    return d
def main():
    vid, rep, srcs = sys.argv[1], int(sys.argv[2]), sys.argv[3:]
    os.makedirs("build_loopmix", exist_ok=True); parts = []; ds = []
    only = [int(x) for x in os.environ.get("ONLY", "").split(",") if x]   # ONLY=11：その番号の部分だけ作り直す（ほかは build_loopmix/ に残っているものを使う）
    for k, s in enumerate(srcs, 1):
        o = f"build_loopmix/{vid}_{k:02d}.mp4"
        if only and k not in only and os.path.exists(o): ds.append(dur(s) * rep); parts.append(o); continue
        ds.append(part(s, o, rep, k, len(srcs), title_of(s))); parts.append(o); print("できた", k, os.path.basename(s), round(ds[-1], 1), "秒", flush=True)
    X = .6; ins = sum((["-i", p] for p in parts), []); fv = ""; fa = ""; last_v, last_a = "[0:v]", "[0:a]"; off = 0
    for i in range(1, len(parts)):
        off += ds[i - 1] - X
        fv += f"{last_v}[{i}:v]xfade=transition=fade:duration={X}:offset={off:.3f}[v{i}];"; fa += f"{last_a}[{i}:a]acrossfade=d={X}[a{i}];"
        last_v, last_a = f"[v{i}]", f"[a{i}]"
    out = f"output/{vid}.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y"] + ins + ["-filter_complex", (fv + fa).rstrip(";"), "-map", last_v, "-map", last_a,
                    "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", out], check=True)
    t = 0; print(out, round(dur(out) / 60, 1), "分"); print("章立て（説明欄に貼る）：")
    for k, (s, d) in enumerate(zip(srcs, ds)):
        print(f"{int(t // 60)}:{int(t % 60):02d} {title_of(s)}"); t += d - X
if __name__ == "__main__":
    main()
