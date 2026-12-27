# make_fonts.py — 使っている文字だけの書体（Noto Serif/Sans CJK JP、SIL OFL）を作る。台本や看板の文字を変えたら動かす
import glob, os, subprocess; os.chdir(os.path.dirname(os.path.abspath(__file__))); ch = "".join(sorted(set("".join(open(f, encoding="utf-8").read() for f in glob.glob("*.js*") if "vendor" not in f)) | set(map(chr, range(32, 127))) | set("年月日0123456789")))
open("/tmp/ch.txt", "w").write(ch)
for f, o in (("NotoSerifCJK-Bold", "serif"), ("NotoSansCJK-Bold", "sans"), ("NotoSansCJK-Regular", "sansr")): subprocess.run(["pyftsubset", f"/usr/share/fonts/opentype/noto/{f}.ttc", "--font-number=0", "--text-file=/tmp/ch.txt", "--flavor=woff2", f"--output-file=fonts/{o}.woff2"], check=True)
