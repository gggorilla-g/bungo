# canonlong.py — 長尺「カノン進行は、なぜ気持ちいいのか」（横長 1920x1080）。ずんだもんの声で、カノン進行だけを約8分
#   持ち主 11/30：「コード進行解説とか行けんじゃね長尺は」「ずんだもんで」「カノン進行で8分ぐらい喋れないかな」→ ショートで人気の「カノン進行を落ちるボールで鳴らす」の答え合わせ
#   絵：ショートと同じ暗い木の部屋。章ごとに見せ方を変える（板とボール／低い音の階段／鍵盤の上の和音／8枚の和音カード）。説明したことは、その場で鳴らす
#   音：ずんだもんの声＋うしろに薄いカノンの和音＋鳴らす場面は木・竹・空洞の木の打音
#   台本：nazo/canonlong/*.json（tools/jacheck を通らないと声にしない）
#   使い方: python3 tools/canonlong.py nazo/canonlong/canon1.json [stills]  → output/canon1.mp4
import json, math, os, subprocess, sys, wave
import numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import kalimba as K
import trendkit as T

W, H, FPS = 1920, 1080, 24
SR = K.SR
FONT = "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc"
GAP, CH_IN, CH_OUT, PLAY_PAD = .45, 1.2, 1.4, .5
_f = {}
def fnt(s):
    if s not in _f: _f[s] = ImageFont.truetype(FONT, s, index=0)
    return _f[s]
def sstep(a, b, x): u = min(1.0, max(0.0, (x - a) / (b - a))); return u * u * (3 - 2 * u)

# ---------- 和音（ニ長調） ----------
NAMES = ["D", "A", "Bm", "F#m", "G", "D", "G", "A"]
VOICE = {"D": (62, 66, 69), "A": (61, 64, 69), "Bm": (62, 66, 71), "F#m": (61, 66, 69), "G": (62, 67, 71)}   # 鍵盤に出す形（となりと同じ音が残るように並べた）
ROOT = {"D": 50, "A": 45, "Bm": 47, "F#m": 42, "G": 43}
BASS = [50, 49, 47, 45, 43, 42, 43, 45]   # 低い音の線：レ ド# シ ラ ソ ファ# ソ ラ
SOLF = {50: "レ", 49: "ド#", 47: "シ", 45: "ラ", 43: "ソ", 42: "ファ#"}
NOTE = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]
MINOR = {"Bm", "F#m"}

# ---------- 声と時間割 ----------
def voices(S, out_dir):
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    A = "vv_assets"; v = S["voice"]
    ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-1.17.3/lib/libvoicevox_onnxruntime.so.1.17.3")
    syn = Synthesizer(ort, OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
    with VoiceModelFile.open(f"{A}/{v['vvm']}") as m: syn.load_voice_model(m)
    rd = sorted(S["read"].items(), key=lambda kv: -len(kv[0])); res = {}
    for ch in S["chapters"]:
        for t in ch["lines"]:
            p = os.path.join(out_dir, f"v{abs(hash((t, v['style'], v['speed'], tuple(rd)))) % 10**10}.wav")
            if not os.path.exists(p):
                r = t
                for a, b in rd: r = r.replace(a, b)
                q = syn.create_audio_query(r, v["style"]); q.speed_scale = v["speed"]; q.pre_phoneme_length = .05; q.post_phoneme_length = .2
                open(p + ".tmp", "wb").write(syn.synthesis(q, v["style"])); os.replace(p + ".tmp", p)
            with wave.open(p) as w: res[t] = (p, w.getnframes() / w.getframerate())
    return res

def timeline(S, V):
    """L: (始まり, 長さ, 文, 章, 行) ／ P: (始まり, 長さ, 鳴らし方, 章) ／ C: (章の始まり, 終わり, 章, 行の始まりの一覧)"""
    t = 1.0; L = []; P = []; C = []
    for ci, ch in enumerate(S["chapters"]):
        c0 = t; t += CH_IN if ci else 4.5; starts = []
        for li, s in enumerate(ch["lines"]):
            starts.append(t); L.append((t, V[s][1], s, ci, li)); t += V[s][1] + GAP
            pl = ch.get("plays", {}).get(str(li))
            if pl: t += PLAY_PAD; P.append((t, pl["sec"], pl, ci)); t += pl["sec"] + PLAY_PAD
        if ch.get("demo"):
            kind = "board" if ch["scene"] in ("play", "end") else "prog"
            P.append((t + .3, ch["demo"], {"kind": kind, "prog": NAMES, "sec": ch["demo"]}, ci)); t += ch["demo"] + .6
        t += CH_OUT; C.append((c0, t, ch, starts))
    return L, P, C, t + 1.5

# ---------- 絵の部品 ----------
DARK = (np.array([.30, .20, .13], np.float32), np.array([.22, .14, .09], np.float32))
def make_bg():
    b = np.zeros((H, W, 3), np.float32); panel = T.wood_stack(W, 120, 9, seed=77, gap=3, tones=DARK)[:H]
    b[:panel.shape[0]] = panel[..., :3] * panel[..., 3:4]; b[panel.shape[0]:] = panel[-1:, :, :3] * .6
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    b *= (1 - .6 * np.clip(np.hypot((xx - W / 2) / W, (yy - H * .45) / H) * 1.5 - .15, 0, 1) ** 1.5)[..., None]; b *= .55
    return np.clip(b, 0, 1).astype(np.float32)
BG = make_bg()
GL = {}
def add_glow(buf, x, y, col, gain, sig=30):
    if sig not in GL: GL[sig] = T.glow(sig)
    T.add_glow(buf, GL[sig], x, y, col, gain)
def ccol(i):   # カノンの板と同じ玉の色：桃 → 橙 → 黄
    u = i / 9; a, b, c = np.array([238, 128, 150.]), np.array([246, 170, 104.]), np.array([240, 214, 112.])
    return tuple(int(v) for v in (a + (b - a) * min(1, u * 2) if u < .5 else b + (c - b) * (u * 2 - 1)))
PADW = T.wood_stack(96, 26, 1, seed=61, gap=0, tones=T.WOOD)
STEP = [T.wood_stack(150, 40, 1, seed=80 + k, gap=0, tones=T.WOOD) for k in range(8)]
CARD = T.wood_stack(150, 110, 1, seed=91, gap=0, tones=(np.array([.80, .62, .42], np.float32), np.array([.64, .45, .28], np.float32)))

# 板とボール（カノンの板と同じ決まり：18秒で左から 12…21 回はねる → 18秒で全部そろう）
NB, CYC = 10, 18.0
BPER = [CYC / (12 + i) for i in range(NB)]; BH = 330.0; BG_ = 8 * BH / BPER[0] ** 2
BXL, BXR, BPADY = 420, 1500, 760
def board_state(tl):
    out = []
    for i in range(NB):
        P_ = BPER[i]; ph = tl % P_ if tl >= 0 else 0.0; y = .5 * BG_ * ph * (P_ - ph) * (BPER[i] / BPER[0]) ** 0 if tl >= 0 else 0
        out.append((y, ph))
    return out
def board_events(t0, dur):
    ev = []
    for i in range(NB):
        k = 0
        while k * BPER[i] <= dur - .2: ev.append((t0 + k * BPER[i], i)); k += 1
    return ev

# ---------- 場面ごとの「いま何を見せるか」 ----------
def chapter_at(C, t):
    for k, (c0, c1, ch, st) in enumerate(C):
        if c0 <= t < c1: return k, c0, c1, ch, st
    return len(C) - 1, *C[-1]
def line_idx(st, t):
    k = -1
    for j, s0 in enumerate(st):
        if t >= s0 - .2: k = j
    return k
def play_at(P, t):
    for p in P:
        if p[0] - .2 <= t < p[0] + p[1] + .3: return p
    return None
def prog_pos(p, t):
    """鳴らしている進行の、いまの和音の番号（1つ 1.3 秒）"""
    if p is None: return None
    n = len(p[2].get("prog", NAMES)); dt = p[2]["sec"] / n
    return int(min(n - 1, max(0, (t - p[0]) // dt)))

def draw_board(buf, d, tl, ci_tone, labels=True):
    st = board_state(tl); DX = (BXR - BXL) / NB; tn = K.canon_tones(ci_tone, 50, 98)
    pts = []
    for i in range(NB):
        x = BXL + (i + .5) * DX; y, ph = st[i]; e_ = ph if tl >= 0 else 9
        T.paste(buf, PADW, int(x - 48), BPADY)
        if e_ < .5: add_glow(buf, x, BPADY + 6, ccol(i), .45 * math.exp(-e_ / .15), 40)
        pts.append((x, BPADY - y - 22))
    lm = np.zeros((H, W), np.uint8); cv2.polylines(lm, [(np.array(pts) * 16).round().astype(np.int32)], False, 255, 3, cv2.LINE_AA, 4)
    lf = lm.astype(np.float32)[..., None] / 255; buf[:] = buf * (1 - lf * .8) + np.array([1.0, .93, .80], np.float32) * lf * .8
    for i, (x, yc) in enumerate(pts): T.blit(buf, SPR[i], x, yc - 2)
    return [(BXL + (i + .5) * DX, NOTE[tn[i] % 12]) for i in range(NB)] if labels else []
SPR = [T.sprite(ccol(i), 22) for i in range(NB)]

def draw_cards(buf, d, prog, hl=None, cur=None, arrows=False, mark=None):
    n = len(prog); x0 = 960 - (n * 170 - 20) / 2; y0 = 420
    for k, nm in enumerate(prog):
        x = x0 + k * 170; a = 1.0 if cur is None or k == cur else .55
        T.paste(buf, CARD, int(x), y0, a)
        if k == cur: add_glow(buf, x + 75, y0 + 55, (255, 214, 140), .55, 60)
        if mark is not None and k == mark: cv2.rectangle(buf, (int(x) - 6, y0 - 6), (int(x) + 156, y0 + 116), (.95, .55, .45), 4, cv2.LINE_AA)
    def txt(dd):
        for k, nm in enumerate(prog):
            x = x0 + k * 170 + 75; col = (40, 26, 16, 255) if nm not in MINOR else (60, 40, 90, 255)
            dd.text((x, y0 + 55), nm, font=fnt(52), fill=col, anchor="mm")
            dd.text((x, y0 + 150), "暗め" if nm in MINOR else "明るい", font=fnt(28), fill=(200, 186, 166, 255), anchor="mm")
        if arrows:
            for k in range(n - 1):
                a_, b_ = ROOT[prog[k]], ROOT[prog[k + 1]]; down = (b_ - a_) % 12 > 6 or (b_ - a_) % 12 == 7
                xm = x0 + k * 170 + 160; dd.text((xm, y0 - 40), "↓大" if (b_ - a_) % 12 in (7,) else ("↑小" if (b_ - a_) % 12 in (1, 2) else "↑"), font=fnt(30), fill=(255, 214, 140, 255) if (b_ - a_) % 12 == 7 else (190, 210, 240, 255), anchor="mm")
    return txt

KX0, KW = 360, 92   # 鍵盤：C4(60)〜C6(84) の白鍵 15 枚
WHITE = [0, 2, 4, 5, 7, 9, 11]
def key_rect(m):
    o, pc = divmod(m - 60, 12); wi = o * 7 + (WHITE.index(pc) if pc in WHITE else WHITE.index(pc - 1))
    if pc in WHITE: return (KX0 + wi * KW, 380, KW - 4, 300, False)
    return (KX0 + wi * KW + KW * .66, 380, KW * .64, 185, True)
def draw_keys(buf, d, lit, keep=()):
    for m in range(60, 85):
        x, y, w, h, blk = key_rect(m)
        if blk: continue
        c = (.86, .84, .80) if m not in lit else ((1.0, .78, .45) if m in keep else (.98, .9, .7))
        cv2.rectangle(buf, (int(x), y), (int(x + w), y + h), c, -1)
    for m in range(60, 85):
        x, y, w, h, blk = key_rect(m)
        if not blk: continue
        c = (.10, .08, .07) if m not in lit else ((1.0, .62, .30) if m in keep else (.85, .65, .40))
        cv2.rectangle(buf, (int(x), y), (int(x + w), y + h), c, -1)
    for m in lit:
        x, y, w, h, blk = key_rect(m); add_glow(buf, x + w / 2, y + h - 30, (255, 190, 120) if m in keep else (255, 230, 170), .6 if m in keep else .3, 34)
    def txt(dd):
        for m in lit:
            x, y, w, h, blk = key_rect(m); dd.text((x + w / 2, 720), NOTE[m % 12], font=fnt(34), fill=(255, 200, 140, 255) if m in keep else (236, 226, 210, 255), anchor="mm")   # 黒鍵も白鍵も、鍵盤の下にそろえて書く
    return txt

def draw_stairs(buf, d, cur, tl):
    x0, y0 = 360, 330
    pts = []
    for k, m in enumerate(BASS):
        x = x0 + k * 160; y = y0 + (50 - m) * 42
        T.paste(buf, STEP[k], int(x), int(y), 1.0 if cur is None or k <= cur else .5)
        if cur == k: add_glow(buf, x + 75, y + 10, (255, 214, 140), .7, 40)
        pts.append((x + 75, y))
    if cur is not None:   # 玉が段をはねて下りる
        k = cur; x, y = pts[k]; u = tl - int(tl) if tl is not None else 0
        T.blit(buf, SPR[3], x, y - 26 - 40 * math.sin(math.pi * min(1, u)) * 0)
    def txt(dd):
        for k, m in enumerate(BASS):
            x, y = pts[k]; dd.text((x, y + 70), SOLF[m], font=fnt(40), fill=(255, 214, 140, 255) if cur == k else (226, 214, 196, 255), anchor="mm")
    return txt

def draw_history(buf, d, li):
    items = [(0, "1653〜1706", "パッヘルベル（ドイツ）"), (2, "300年以上前", "いつ書かれたかは不明"), (4, "バイオリン3つ＋低音", "低音は同じ8つの音をくり返す"), (7, "カノン", "同じ旋律を、遅れて追いかける"), (10, "1919", "楽譜の出版"), (11, "1968", "この録音から広く知られる")]
    shown = [it for it in items if li >= it[0]]
    def txt(dd):
        for k, (l0, big, small) in enumerate(shown[-4:]):
            y = 250 + k * 150; a = 255 if k == len(shown[-4:]) - 1 else 150
            dd.text((520, y), big, font=fnt(58), fill=(255, 214, 140, a), anchor="lm"); dd.text((520, y + 58), small, font=fnt(32), fill=(226, 214, 196, a), anchor="lm")
    return txt

# ---------- 文字 ----------
import budoux
PARSER = budoux.load_default_japanese_parser()
def wrap(s, size, maxw):
    ph = PARSER.parse(s); lines = [""]
    for p in ph:
        if fnt(size).getlength(lines[-1] + p) > maxw and lines[-1]: lines.append(p)
        else: lines[-1] += p
    return lines

def render(S, out):
    V = voices(S, "build_canonlong"); L, P, C, DUR = timeline(S, V); NF = int(DUR * FPS)
    def frame(fi):
        t = fi / FPS; buf = BG.copy(); k, c0, c1, ch, st = chapter_at(C, t); li = line_idx(st, t); sc = ch["scene"]; p = play_at(P, t); texts = []
        g = sstep(c0, c0 + .8, t) * (1 - sstep(c1 - .7, c1, t))
        sub = np.zeros_like(buf); labels = []
        if sc in ("play", "end"):
            pb = p if (p is not None and p[2]["kind"] == "board") else None
            tl = (t - pb[0]) if pb else -1; cit = int((tl // (CYC / 8)) % 8) if tl >= 0 else 0
            sub = buf.copy(); labels = draw_board(sub, None, tl, cit); sub -= buf
            if pb and tl >= 0: texts.append(("chord", NAMES[cit]))
        elif sc == "history": texts.append(("fn", draw_history(sub, None, li)))
        elif sc == "bass":
            cur = None; tl = None
            if p is not None and p[2]["kind"] == "bass": u = (t - p[0]) / (p[1] / 16); cur = int(u) % 8; tl = u
            elif li >= 2: cur = min(5, max(0, int((t - st[2]) / .9))) if li <= 4 else 7
            tmp = buf.copy(); fn = draw_stairs(tmp, None, cur, tl); sub = tmp - buf; texts.append(("fn", fn))
        elif sc == "keys":
            frm, to, keep = 0, None, ()
            if p is not None and p[2]["kind"] == "pair": frm = 1 if (t - p[0]) > p[1] / 2 else 0
            elif p is not None and p[2]["kind"] == "pair2": seq = [2, 3, 4, 5]; frm = seq[int(min(3, (t - p[0]) // (p[1] / 4)))]
            elif p is not None: frm = prog_pos(p, t)
            else: frm = {0: 0, 1: 0, 2: 1, 3: 1, 4: 3, 5: 2, 6: 2}.get(li, int((t - c0) // 1.6) % 8)
            nm = NAMES[frm]; prev = NAMES[frm - 1] if frm > 0 else None
            lit = VOICE[nm]; keep = tuple(m for m in lit if prev and m in VOICE[prev]) if li >= 2 or p is not None else ()
            tmp = buf.copy(); fn = draw_keys(tmp, None, lit, keep); sub = tmp - buf; texts.append(("fn", fn)); texts.append(("chord", nm))
        elif sc in ("pattern", "vary", "songs"):
            prog = p[2].get("prog", NAMES) if p is not None else NAMES; cur = prog_pos(p, t) if p is not None else None
            mark = p[2].get("hl") if p is not None else None
            if sc == "pattern" and p is None and 1 <= li <= 3: cur = {1: 1, 2: 3}.get(li, None)
            tmp = buf.copy(); fn = draw_cards(tmp, None, prog, cur=cur, arrows=(sc == "pattern"), mark=mark); sub = tmp - buf; texts.append(("fn", fn))
        buf += sub * g
        fade = sstep(0, 1.5, t) * (1 - sstep(DUR - 3, DUR - .3, t))
        img = Image.fromarray((np.clip(buf * fade, 0, 1) * 255 + .5).astype(np.uint8)).convert("RGBA"); ov = Image.new("RGBA", (W, H), (0, 0, 0, 0)); d = ImageDraw.Draw(ov)
        ag = int(255 * g * fade)
        for kind, v in texts:
            if kind == "fn": v(d)
            if kind == "chord": d.text((960, 230), f"いまの和音  {v}", font=fnt(40), fill=(236, 226, 210, ag), anchor="mm")
        for x, nm in labels: d.text((x, BPADY + 70), nm, font=fnt(34), fill=(236, 226, 210, ag), anchor="mm")
        if t < 6.5:
            a = sstep(.8, 1.8, t) * (1 - sstep(5, 6.4, t)); d.text((960, 470), S["title"], font=fnt(78), fill=(255, 226, 170, int(240 * a)), anchor="mm")
            d.text((960, 570), S["sub"], font=fnt(36), fill=(220, 206, 186, int(220 * a)), anchor="mm")
        if ch.get("label") and c0 + .5 < t < c1 - .4:
            a = sstep(c0 + .5, c0 + 1.3, t) * (1 - sstep(c1 - 1.2, c1 - .4, t)); d.text((110, 90), ch["label"], font=fnt(40), fill=(255, 214, 140, int(230 * a)), anchor="lm")
        for t0, du, s, ci, li_ in L:   # テロップ
            if t0 - .15 < t < t0 + du + .35:
                a = sstep(t0 - .15, t0 + .05, t) * (1 - sstep(t0 + du + .1, t0 + du + .35, t)); ls = wrap(s, 50, 1560)
                for kk, ln in enumerate(ls):
                    y = 985 - (len(ls) - 1 - kk) * 66; d.text((963, y + 3), ln, font=fnt(50), fill=(0, 0, 0, int(170 * a)), anchor="mm"); d.text((960, y), ln, font=fnt(50), fill=(246, 240, 228, int(245 * a)), anchor="mm")
        return np.asarray(Image.alpha_composite(img, ov).convert("RGB"))
    if out == "stills":
        os.makedirs("build_canonlong/st", exist_ok=True); marks = []
        for c0, c1, ch, st in C: marks += [c0 + (c1 - c0) * .35, c0 + (c1 - c0) * .7]
        marks += [p[0] + p[1] * .5 for p in P]
        ims = [Image.fromarray(frame(int(m * FPS))).resize((640, 360)) for m in sorted(marks)]
        sheet = Image.new("RGB", (640 * 4, 360 * ((len(ims) + 3) // 4))); [sheet.paste(im, (640 * (i % 4), 360 * (i // 4))) for i, im in enumerate(ims)]; sheet.save("build_canonlong/st/sheet.jpg", quality=85)
        print("長さ", round(DUR, 1), "章", [(round(a), round(b), ch["scene"]) for a, b, ch, _ in C]); return
    tmp = out + ".v.mp4"
    pr = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "20", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(NF): pr.stdin.write(np.ascontiguousarray(frame(fi)).tobytes())
    pr.stdin.close(); pr.wait()
    wav = "build_canonlong/a.wav"; audio(S, V, L, P, C, DUR, wav)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", wav, "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", out + ".tmp.mp4"], check=True)
    os.replace(out + ".tmp.mp4", out); os.remove(tmp); print(out, round(DUR, 1))

def audio(S, V, L, P, C, DUR, path):
    from scipy.signal import resample_poly
    N = int(SR * DUR); st = np.zeros((N, 2), np.float32)
    def put(t, x, vel, pan=.5):
        a = int(t * SR)
        if a < 0 or a >= N: return
        k = min(len(x), N - a); st[a:a + k, 0] += x[:k] * vel * math.cos(pan * math.pi / 2); st[a:a + k, 1] += x[:k] * vel * math.sin(pan * math.pi / 2)
    voice = np.zeros(N, np.float32)
    for t0, du, s, ci, li in L:
        with wave.open(V[s][0]) as w: x = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768; sr = w.getframerate()
        x = resample_poly(x, SR, sr).astype(np.float32); x /= np.abs(x).max() + 1e-9; a = int(t0 * SR); k = min(len(x), N - a); voice[a:a + k] += x[:k] * .72
    MATS3 = ("wood", "bamboo", "hollow")
    for t0, du, pl, ci in P:
        kd = pl["kind"]
        if kd == "board":
            for (te, i) in board_events(t0, du):
                cit = int(((te - t0) // (CYC / 8)) % 8); m = K.canon_tones(cit, 50, 98)[i]; put(te, K.knock(m, .85, MATS3[i % 3], i % 7), .55 + .25 * (1 - i / NB), .15 + .7 * i / (NB - 1))
        elif kd == "bass":
            dt = du / 16
            for j in range(16): put(t0 + j * dt, K.knock(BASS[j % 8] + 12, .9, "hollow", j % 7), .9, .5)
        elif kd in ("pair", "pair2", "prog"):
            prog = pl.get("prog") or (["D", "A"] if kd == "pair" else ["Bm", "F#m", "G", "D"]); dt = du / len(prog)
            for j, nm in enumerate(prog):
                tc = t0 + j * dt; put(tc, K.knock(ROOT[nm] + 12, .9, "hollow", j % 7), .8, .4)
                for q, m in enumerate(VOICE[nm]): put(tc + .12 + q * .14, K.knock(m + 12, .8, MATS3[q], j % 7), .55, .35 + .15 * q)
                put(tc + dt * .55, K.knock(VOICE[nm][-1] + 12, .7, "wood", 3), .4, .7)
    music = st.copy(); st[:] = 0
    tt = np.arange(N) / SR
    pad = K.pad([K.CANON[i % 8] for i in range(int(DUR / 2.4) + 2)], 2.4, DUR, .04)[:N]   # うしろに薄いカノンの和音（話しているあいだは、さらに下げる）
    env = np.zeros(N, np.float32); win = int(SR * .3)
    vs = np.abs(voice) > .02; vc = np.convolve(vs.astype(np.float32), np.ones(win) / win, "same") > .05
    duck = np.where(vc, .55, 1.0).astype(np.float32); duck = np.convolve(duck, np.ones(win) / win, "same")
    st += music + (pad * duck)[:, None]
    st = K.room(st, .16, 1.4); st += voice[:, None]
    st *= (np.minimum(1, tt / 1.0) * np.minimum(1, (DUR - tt) / 2.5))[:, None]
    rms = float(np.sqrt((st[np.abs(st).max(1) > 1e-4] ** 2).mean())); st = np.tanh(st / rms * .14 * 1.2) / 1.2
    with wave.open(path, "wb") as w: w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype(np.int16).tobytes())

if __name__ == "__main__":
    S = json.load(open(sys.argv[1])); os.makedirs("build_canonlong", exist_ok=True); os.makedirs("output", exist_ok=True)
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "jacheck")); import check as JC
    if JC.run(sys.argv[1], yomi=False): sys.exit("台本チェックを通っていない。tools/jacheck/check.py の指摘を直してから")
    mode = sys.argv[2] if len(sys.argv) > 2 else "all"
    render(S, "stills" if mode == "stills" else f"output/{os.path.splitext(os.path.basename(sys.argv[1]))[0]}.mp4")
