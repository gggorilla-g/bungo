# canon_font.py — 玉ならべ（game/canon_sort.html）に、使っている字だけの Noto Sans JP Bold を埋めこむ（外部通信なし）
import re, base64, subprocess, sys
p = sys.argv[1] if len(sys.argv) > 1 else "game/canon_sort.html"; s = open(p).read()
body = re.sub(r'<script type="application/json" id="woodsnd">.*?</script>', '', s, flags=re.S)
chars = set(ch for ch in body if ord(ch) > 32) | set("0123456789.,:・（）()−-+×点秒回個")
open("/tmp/canon_chars.txt", "w").write("".join(sorted(chars)))
subprocess.run(["pyftsubset", "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc", "--font-number=0", "--text-file=/tmp/canon_chars.txt",
                "--flavor=woff2", "--output-file=/tmp/canon_font.woff2", "--layout-features=*"], check=True)
b = base64.b64encode(open("/tmp/canon_font.woff2", "rb").read()).decode()
s = re.sub(r'url\(data:font/woff2;base64,[^)]*\)', 'url(data:font/woff2;base64,' + b + ')', s, count=1)
open(p, "w").write(s); print("font bytes", len(b))
