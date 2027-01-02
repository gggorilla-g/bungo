# canonlongpart.py — カノン全曲の横長版（canonlongmove.py）を区切って書き出す。orch.yml から part <始めのコマ> <終わりのコマ> <出力>
#   前後に15コマずつ余分に描く（つなぐときに0.5秒かけて混ぜるので、区切りの境めが見えない）。全体は 357.5秒 × 60fps ＝ 21450コマ
import os, sys, runpy
HERE = os.path.dirname(os.path.abspath(__file__)); N, PAD = 21450, 15
if __name__ == '__main__':
    a, b, o = int(sys.argv[2]), int(sys.argv[3]), sys.argv[4]; a, b = max(0, a - PAD), min(N, b + PAD)
    os.environ.update(FROM='-.25', S=os.environ.get('SS', '1.5'), FPS='60', T0=repr(a / 60), SEC=repr((b - a) / 60), PART='1', J=str(os.cpu_count())); sys.argv = ['canonlongmove.py', o]; runpy.run_path(os.path.join(HERE, 'canonlongmove.py'), run_name='__main__')
