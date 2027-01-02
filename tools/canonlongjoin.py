# canonlongjoin.py — カノン全曲の横長版の20区間を、境めを0.5秒（30コマ）かけて混ぜながら1本につなぐ。1区間ずつ取ってきて使ったら消す（空きが少ないので）
#   使い方：SINCE=<書き出しを始めた時刻（秒）> canonlongjoin.py <音.wav> <出力.mp4>
import os, sys, subprocess as sp, shutil, numpy as np
#   この入れ物は空きが少ないので、出力は /dev/shm（メモリの上）に置く
N, PAD, W, H = 21450, 15, 1920, 1080; FB = W * H * 3 // 2; R = lambda c, **k: sp.run(c, check=True, **k)
def get(p):
    d = '/dev/shm/cl_part'; shutil.rmtree(d, ignore_errors=True); os.makedirs(d); u = sp.check_output(['git', 'remote', 'get-url', 'origin'], text=True).strip()
    R(['git', 'init', '-q', d]); R(['git', '-C', d, 'fetch', '-q', '--depth', '1', u, f'out-orch-{p}cl'])
    t = int(sp.check_output(['git', '-C', d, 'log', '-1', '--format=%ct', 'FETCH_HEAD'])); assert t >= int(os.environ['SINCE']), f'{p} 番が古い'
    R(['git', '-C', d, 'checkout', '-q', 'FETCH_HEAD']); shutil.rmtree(d + '/.git'); R(['openssl', 'pkeyutl', '-decrypt', '-inkey', os.path.expanduser('~/.keys/onj.pem'), '-in', d + '/k.enc', '-out', d + '/k.txt'])
    R(f'openssl enc -d -aes-256-cbc -pbkdf2 -in {d}/v.enc -pass file:{d}/k.txt | tar xf - -C {d}', shell=True); os.remove(d + '/v.enc'); return f'{d}/o/{p:02d}.mp4'
wav, out = sys.argv[1:]; enc = sp.Popen(['ffmpeg', '-v', 'error', '-y', '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-s', f'{W}x{H}', '-r', '60', '-i', '-', '-i', wav, '-c:v', 'libx264', '-preset', 'fast', '-crf', os.environ.get('CRF', '18'), '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '320k', '-t', str(N / 60), '-af', f'afade=t=in:d=0.05,afade=t=out:st={N/60-1.2}:d=1.2', '-movflags', '+faststart', out], stdin=sp.PIPE)
tail, wrote = [], 0
for p in range(20):
    a, b = 4 * N * p // 80, 4 * N * (p + 1) // 80; a0, b0 = max(0, a - PAD), min(N, b + PAD); f = get(p); dec = sp.Popen(['ffmpeg', '-v', 'error', '-i', f, '-f', 'rawvideo', '-pix_fmt', 'yuv420p', '-'], stdout=sp.PIPE); nt, dm = [], 0.
    for i in range(a0, b0):
        x = np.frombuffer(dec.stdout.read(FB), np.uint8); assert x.size == FB, (p, i)
        if tail: y = tail.pop(0); w = (i - a0 + .5) / (2 * PAD); dm = max(dm, float(np.abs(x.astype(np.int16) - y).mean())); x = np.round(y * (1 - w) + x * w).astype(np.uint8)
        if p < 19 and i >= b - PAD: nt.append(x.copy())
        else: enc.stdin.write(x.tobytes()); wrote += 1
    assert not dec.stdout.read(1); dec.wait(); tail = nt; print(p, a0, b0, '境めの差', round(dm, 2), flush=True)
enc.stdin.close(); assert enc.wait() == 0 and wrote == N; shutil.rmtree('/dev/shm/cl_part'); print('できた', out, wrote)
