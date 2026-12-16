# canon_drop_build.py — game/canon_drop.src.html に、字（Noto Sans JP の Medium と Light。使う字だけ）と絵（動画と同じ木の壁・柱・板・玉。build_game/art.json）を埋めこむ
#   → game/canon_drop.html（Claude のページ用）と docs/play/canon-drop/index.html（GitHub Pages・Playables SDK つき）
import re, base64, subprocess, sys, os
SRC, OUT, PAGE = (sys.argv[1:4] if len(sys.argv) > 3 else ("game/canon_drop.src.html", "game/canon_drop.html", "docs/play/canon-drop/index.html"))
s = open(SRC).read()
body = re.sub(r'<script type="application/json" id="woodsnd">.*?</script>', '', s, flags=re.S)
chars = set(ch for ch in body if ord(ch) > 32) | set("0123456789.,:+−-√∝ 秒s")
open("/tmp/cd_chars.txt", "w").write("".join(sorted(chars)))
for tag, w in (("__FONT_M__", "Medium"), ("__FONT_L__", "Light")):
    subprocess.run(["pyftsubset", f"/usr/share/fonts/opentype/noto/NotoSansCJK-{w}.ttc", "--font-number=0", "--text-file=/tmp/cd_chars.txt", "--flavor=woff2", f"--output-file=/tmp/cd_{w}.woff2"], check=True)
    s = s.replace(tag, base64.b64encode(open(f"/tmp/cd_{w}.woff2", "rb").read()).decode())
s = s.replace("__ART__", open("build_game/art.json").read())
open(OUT, "w").write(s)
p = s.replace('<title>', '<script src="https://www.youtube.com/game_api/v1"></script>\n<title>', 1)
p = '<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n' + p
os.makedirs(os.path.dirname(PAGE), exist_ok=True); open(PAGE, "w").write(p); open("build_playables/" + os.path.basename(OUT), "w").write(p.replace('<script src="https://www.youtube.com/game_api/v1"></script>\n', ''))
print(len(s))
