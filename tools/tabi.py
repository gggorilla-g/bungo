# tabi.py — ずんだもんの「縛り旅」：地図の上を、決まりを守って進む（雑学チャンネル・縦のショート）
#   持ち主 11/29：GeoScopeNippon の「普通列車だけで最北から最南へ」を見て「こういうの雑学に良さそう」「作ってください。我々はずんだもんでいきます」
#   まねたのは仕組み（地図の上を決まりどおりに進み、時計・距離が増える → 何日かかる？）だけ。題材・地図・絵・声・音は自前
#   1本目：東海道を歩く（日本橋 → 三条大橋、53の宿場）。数字は国交省・国立国会図書館の説明に合わせる（台本の sources）
#   地図：Natural Earth（パブリックドメイン）の海岸線を nazo/tabi/map_tokaido.json に切り出したもの
#   ずんだもんの立ち絵は assets/enc/parts（CI で復号）。無いときは仮の丸で描く（構図の確認用）
#   python3 tools/tabi.py nazo/tabi/tokaido.json [stills] → output/tabi_tokaido.mp4
import json, math, os, sys, wave, subprocess
import numpy as np, cv2
from PIL import Image, ImageDraw
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trendkit as T
import kalimba as K

W, H, FPS, SR = T.W, T.H, 30, T.SR
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 日本橋・53の宿場・三条大橋（緯度・経度。地図の上の位置の目安）
ST = [("日本橋", 35.684, 139.775), ("品川", 35.620, 139.741), ("川崎", 35.533, 139.703), ("神奈川", 35.472, 139.630), ("保土ヶ谷", 35.444, 139.596), ("戸塚", 35.397, 139.533),
      ("藤沢", 35.343, 139.488), ("平塚", 35.329, 139.343), ("大磯", 35.309, 139.313), ("小田原", 35.255, 139.155), ("箱根", 35.190, 139.025), ("三島", 35.118, 138.918),
      ("沼津", 35.098, 138.862), ("原", 35.127, 138.792), ("吉原", 35.163, 138.693), ("蒲原", 35.118, 138.603), ("由比", 35.106, 138.555), ("興津", 35.054, 138.512),
      ("江尻", 35.016, 138.488), ("府中", 34.975, 138.383), ("丸子", 34.948, 138.334), ("岡部", 34.919, 138.280), ("藤枝", 34.873, 138.255), ("島田", 34.835, 138.177),
      ("金谷", 34.817, 138.128), ("日坂", 34.777, 138.072), ("掛川", 34.770, 138.015), ("袋井", 34.748, 137.927), ("見附", 34.720, 137.855), ("浜松", 34.705, 137.735),
      ("舞坂", 34.686, 137.611), ("新居", 34.693, 137.562), ("白須賀", 34.689, 137.507), ("二川", 34.723, 137.443), ("吉田", 34.770, 137.392), ("御油", 34.840, 137.320),
      ("赤坂", 34.847, 137.304), ("藤川", 34.928, 137.217), ("岡崎", 34.953, 137.163), ("池鯉鮒", 35.002, 137.046), ("鳴海", 35.080, 136.950), ("宮", 35.120, 136.906),
      ("桑名", 35.068, 136.695), ("四日市", 34.966, 136.624), ("石薬師", 34.893, 136.538), ("庄野", 34.873, 136.514), ("亀山", 34.854, 136.454), ("関", 34.853, 136.394),
      ("坂下", 34.880, 136.335), ("土山", 34.938, 136.276), ("水口", 34.966, 136.168), ("石部", 35.006, 136.067), ("草津", 35.020, 135.960), ("大津", 35.008, 135.865), ("三条大橋", 35.009, 135.772)]
TOTAL_KM = 492.0                                  # 日本橋〜三条大橋 約492km（国交省 横浜国道事務所）
SPEED, SPEED_YAMA, DAY0, DAY1 = 4.0, 2.4, 6.0, 17.0   # 歩く速さ km/時（箱根の山道は遅い）、歩くのは朝6時〜夕方5時（休み1時間）＝平地で1日40km（約10里）
COS = math.cos(math.radians(35.0))

def segkm():
    d = []
    for (a, la, lo), (b, lb, lob) in zip(ST, ST[1:]): d.append(math.hypot((lob - lo) * COS * 111.0, (lb - la) * 111.0))
    d = np.array(d); return d * TOTAL_KM / d.sum()                                          # 直線の長さを、実際の道のり 492km にそろえる
SEG = segkm(); CUM = np.concatenate([[0], np.cumsum(SEG)]); IDX = {n: i for i, (n, _, _) in enumerate(ST)}
YAMA = (IDX["小田原"], IDX["三島"]); BOAT = (IDX["宮"], IDX["桑名"])
def walk_schedule():
    """道のり → 何日目の何時に着くか。歩くのは毎日 6:00〜16:00（うち1時間休み＝9時間）。山道は遅い。七里の渡しは船（約4時間）"""
    ev = [(0.0, DAY0)]; day, hour = 0, DAY0; nights = []
    for i, km in enumerate(SEG):
        v = SPEED_YAMA if YAMA[0] <= i < YAMA[1] else SPEED; need = km / v if not (i == BOAT[0]) else 4.0; done = 0.0
        while need > 1e-9:
            limit = DAY1 - hour - (1.0 if hour < 11 else 0.0)                              # その日に歩ける残り時間
            if limit <= 1e-9: nights.append(CUM[i] + done / (km / v if i != BOAT[0] else 4.0) * km); day += 1; hour = DAY0; continue
            st = min(need, limit); need -= st; done += st; hour += st + (1.0 if hour < 11 <= hour + st else 0.0)
        ev.append((CUM[i + 1], day * 24 + hour))
    return np.array(ev), nights
EVT, NIGHTS = walk_schedule()
def trip_hours(km): return float(np.interp(km, EVT[:, 0], EVT[:, 1]))
ARRIVE_DAY = int(EVT[-1, 1] // 24) + 1

if __name__ == "__main__" and sys.argv[1:2] == ["plan"]:
    print("着くのは", ARRIVE_DAY, "日目", round(EVT[-1, 1] % 24, 1), "時", "夜", len(NIGHTS)); sys.exit()

# ---------- 地図（大きく1枚描いておき、毎コマ切り出す） ----------
S0 = 900.0; LON0, LAT0, LON1, LAT1 = 134.8, 36.8, 141.0, 33.3
MW, MH = int((LON1 - LON0) * COS * S0), int((LAT0 - LAT1) * S0)
def mp(lon, lat): return ((lon - LON0) * COS * S0, (LAT0 - lat) * S0)
def make_map():
    d = json.load(open(os.path.join(ROOT, "nazo/tabi/map_tokaido.json")))
    yy = np.linspace(0, 1, MH)[:, None, None]; img = (np.array([22, 58, 92]) * (1 - yy) + np.array([14, 40, 70]) * yy) * np.ones((1, MW, 1))
    img = img.astype(np.uint8); land = np.zeros((MH, MW), np.uint8)
    for ring in d["land"]: cv2.fillPoly(land, [np.array([mp(a, b) for a, b in ring], np.int32)], 255, cv2.LINE_AA)
    for ring in d["lakes"]: cv2.fillPoly(land, [np.array([mp(a, b) for a, b in ring], np.int32)], 0, cv2.LINE_AA)
    rng = np.random.default_rng(2); nz = cv2.GaussianBlur(rng.normal(0, 1, (MH // 8, MW // 8)).astype(np.float32), (0, 0), 3); nz = cv2.resize(nz, (MW, MH)) * 10
    lf = land.astype(np.float32)[..., None] / 255; green = np.stack([66 + nz, 112 + nz * 1.4, 64 + nz * .6], -1)
    coast = cv2.GaussianBlur(land, (0, 0), 6).astype(np.float32) / 255; shore = np.clip((coast - .02) * 4, 0, 1) * (1 - lf[..., 0])   # 浅い海の明るい帯
    img = img * (1 - lf) + green * lf; img = img + (shore[..., None] * np.array([30, 50, 50]))
    edge = cv2.Canny(land, 50, 150); img[edge > 0] = (img[edge > 0] * .6 + np.array([190, 210, 180]) * .4)
    return np.clip(img, 0, 255).astype(np.uint8)
PTS = np.array([mp(lo, la) for _, la, lo in ST], np.float64)
def pos_km(km):
    i = int(np.clip(np.searchsorted(CUM, km, "right") - 1, 0, len(SEG) - 1)); f = (km - CUM[i]) / SEG[i]; return PTS[i] + (PTS[i + 1] - PTS[i]) * min(1, max(0, f)), i

# ---------- 声 ----------
def voices(S):
    from voicevox_core.blocking import Onnxruntime, OpenJtalk, Synthesizer, VoiceModelFile
    A = os.path.join(ROOT, "vv_assets"); v = S["voice"]; os.makedirs("build_tabi", exist_ok=True)
    ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-1.17.3/lib/libvoicevox_onnxruntime.so.1.17.3"); syn = Synthesizer(ort, OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
    with VoiceModelFile.open(f"{A}/{v['vvm']}") as m: syn.load_voice_model(m)
    rd = sorted(S["read"].items(), key=lambda kv: -len(kv[0])); out = {}
    for ln in S["lines"]:
        r = ln["say"]
        for a, b in rd: r = r.replace(a, b)
        q = syn.create_audio_query(r, v["style"]); q.speed_scale = v["speed"]; q.pre_phoneme_length = .05; q.post_phoneme_length = .15
        w = syn.synthesis(q, v["style"]); p = f"build_tabi/{ln['id']}.wav"; open(p, "wb").write(w)
        with wave.open(p) as f_: x = np.frombuffer(f_.readframes(f_.getnframes()), np.int16).astype(np.float32) / 32768; sr = f_.getframerate()
        out[ln["id"]] = (x, sr)
    return out

# ---------- 時間割（旅の道のり ↔ 動画の時刻） ----------
def plan(S, V):
    L = {l["id"]: l for l in S["lines"]}; dur = {k: len(x) / sr for k, (x, sr) in V.items()}; G = .25
    t = .3; items = []
    for k in ("hook", "rule"): items.append((t, k)); t += dur[k] + G
    T_GO = t; km_ev = [(0.0, "go")] + [(CUM[IDX[L[k]["at"]]], k) for k in ("hakone", "oi", "shichiri")]
    keys = [(0.0, 0.0)]; vt = T_GO; KM_PER_S = 22.0                                   # ふだんは1秒に22km 進む。話している間は1秒に4km
    for j, (km, k) in enumerate(km_ev):
        if j: vt += (km - keys[-1][1]) / KM_PER_S; keys.append((vt, km))
        items.append((vt, k)); slow = dur[k] + G; vt += slow; keys.append((vt, km + 4.0 * slow))
    vt += (TOTAL_KM - keys[-1][1]) / KM_PER_S; keys.append((vt, TOTAL_KM)); T_GOAL = vt
    t = T_GOAL + .4
    for k in ("goal", "fact"): items.append((t, k)); t += dur[k] + G
    DUR = t + 1.6; keys = [(0, 0)] + [(a + 0, b) for a, b in keys[1:]]
    kt = np.array([T_GO] + [a for a, b in keys[1:]]); kk = np.array([0.0] + [b for a, b in keys[1:]])
    return items, dur, (kt, kk), T_GO, T_GOAL, DUR

# ---------- ずんだもん ----------
PARTS = os.path.join(ROOT, "assets/enc/parts"); _zc = {}
def zunda(face, h, mouth):
    for f in (face, "通常"):
        p = f"{PARTS}/{f}_{mouth}_0.png"
        if (p, h) in _zc: return _zc[(p, h)]
        if os.path.exists(p): im = Image.open(p).convert("RGBA"); _zc[(p, h)] = im.resize((int(im.width * h / im.height), h), Image.LANCZOS); return _zc[(p, h)]
    k = ("仮", h, mouth)                                                                      # 素材が無いとき（ローカルの確認用）：仮の丸
    if k not in _zc:
        im = Image.new("RGBA", (int(h * .75), h), (0, 0, 0, 0)); d = ImageDraw.Draw(im); w = im.width
        d.ellipse([w * .1, h * .25, w * .9, h * .85], fill=(150, 220, 120, 255), outline=(40, 90, 40, 255), width=6); d.text((w / 2, h * .55), "仮", font=T.fnt(80), fill=(40, 90, 40, 255), anchor="mm")
        if mouth: d.ellipse([w * .42, h * .66, w * .58, h * .74], fill=(120, 40, 40, 255))
        _zc[k] = im
    return _zc[k]

def render(spec, stills=False):
    S = json.load(open(spec)); V = voices(S); items, dur, (kt, kk), T_GO, T_GOAL, DUR = plan(S, V); NF = int(DUR * FPS)
    MAP = make_map(); L = {l["id"]: l for l in S["lines"]}
    env = {}
    for k, (x, sr) in V.items():                                                              # 口パク用の音量（30コマ/秒）
        n = int(len(x) / sr * FPS) + 1; env[k] = np.array([np.sqrt((x[int(i * sr / FPS):int((i + 1) * sr / FPS)] ** 2).mean() + 1e-12) for i in range(n)])
    def km_at(t): return float(np.interp(t, kt, kk)) if t >= T_GO else 0.0
    def cur_line(t):
        for (t0, k) in items:
            if t0 <= t < t0 + dur[k] + .2: return t0, k
        return None, None
    camc = [None]
    def make_frame(fi):
        t = fi / FPS; km = km_at(t); (wx, wy), si = pos_km(km)
        over = (1 - T.sstep(T_GO - .2, T_GO + .9, t)) + T.sstep(T_GOAL + .3, T_GOAL + 2.0, t)          # 最初と最後は全体を見せる
        allc = PTS.mean(0); sc = 1.0 * (1 - min(1, over)) + .24 * min(1, over)
        cx, cy = (wx, wy + 120) if over < 1 else (allc[0], allc[1])
        cx = cx * (1 - min(1, over)) + allc[0] * min(1, over); cy = cy * (1 - min(1, over)) + allc[1] * min(1, over)
        if camc[0] is None or stills: camc[0] = (cx, cy)
        camc[0] = (camc[0][0] + (cx - camc[0][0]) * .18, camc[0][1] + (cy - camc[0][1]) * .18); ccx, ccy = camc[0]
        M = np.float32([[sc, 0, W / 2 - ccx * sc], [0, sc, 800 - ccy * sc]]); img = cv2.warpAffine(MAP, M, (W, H), flags=cv2.INTER_LINEAR, borderValue=(14, 40, 70))
        P = PTS * sc + np.array([W / 2 - ccx * sc, 800 - ccy * sc]); wp = np.array([wx, wy]) * sc + np.array([W / 2 - ccx * sc, 800 - ccy * sc])
        for i in range(len(P) - 1):                                                           # 道：これから（点線）、歩いた所（赤）
            a, b = P[i], P[i + 1]
            if CUM[i + 1] <= km: cv2.line(img, tuple(a.astype(int)), tuple(b.astype(int)), (230, 60, 60), max(3, int(9 * sc)), cv2.LINE_AA)
            elif CUM[i] < km: cv2.line(img, tuple(a.astype(int)), tuple(wp.astype(int)), (230, 60, 60), max(3, int(9 * sc)), cv2.LINE_AA); cv2.line(img, tuple(wp.astype(int)), tuple(b.astype(int)), (240, 240, 220), max(2, int(3 * sc)), cv2.LINE_AA)
            else:
                n = max(2, int(np.hypot(*(b - a)) / 14))
                for q in range(0, n, 2): p0 = a + (b - a) * q / n; p1 = a + (b - a) * min(1, (q + 1) / n); cv2.line(img, tuple(p0.astype(int)), tuple(p1.astype(int)), (240, 240, 220), max(2, int(3 * sc)), cv2.LINE_AA)
        for i, p in enumerate(P):
            done = CUM[i] <= km + 1e-6; r = max(4, int(9 * sc)); cv2.circle(img, tuple(p.astype(int)), r, (255, 255, 255) if done else (200, 200, 190), -1, cv2.LINE_AA); cv2.circle(img, tuple(p.astype(int)), r, (90, 30, 30), 2, cv2.LINE_AA)
        im = Image.fromarray(img).convert("RGBA"); d = ImageDraw.Draw(im, "RGBA")
        for i, p in enumerate(P):                                                             # 通ったばかりの宿場の名前
            if 0 < i and CUM[i] <= km and over < .5:
                tp = float(np.interp(CUM[i], kk, kt)); a = max(0.0, 1 - (t - tp) / 1.6)
                if a > 0: d.text((p[0] + 18, p[1] - 30), ST[i][0], font=T.fnt(40), fill=(255, 255, 255, int(255 * a)), anchor="lm", stroke_width=5, stroke_fill=(30, 30, 30, int(220 * a)))
        if over > .5:
            for i in (0, IDX["箱根"], IDX["大井川"] if "大井川" in IDX else IDX["島田"], IDX["宮"], len(P) - 1): d.text((P[i][0], P[i][1] - 34), ST[i][0], font=T.fnt(34), fill=(255, 255, 255, 230), anchor="mm", stroke_width=4, stroke_fill=(30, 30, 30, 220))
        boat = BOAT[0] <= si < BOAT[1] and over < 1                                            # 歩く人（七里の渡しの間は舟）
        if boat: d.polygon([(wp[0] - 34, wp[1]), (wp[0] + 34, wp[1]), (wp[0] + 22, wp[1] + 18), (wp[0] - 22, wp[1] + 18)], fill=(120, 80, 40, 255)); d.line([(wp[0], wp[1]), (wp[0], wp[1] - 44)], fill=(80, 60, 40, 255), width=4); d.polygon([(wp[0] + 2, wp[1] - 42), (wp[0] + 30, wp[1] - 10), (wp[0] + 2, wp[1] - 10)], fill=(240, 240, 230, 255))
        else: d.ellipse([wp[0] - 22, wp[1] - 22, wp[0] + 22, wp[1] + 22], fill=(150, 220, 120, 255), outline=(255, 255, 255, 255), width=5)
        hrs = trip_hours(km); day = int(hrs // 24) + 1; hh = hrs % 24
        if t >= T_GO:                                                                          # 夜：宿場にとまる（ふっと暗くなる）
            for nk in NIGHTS:
                tn = float(np.interp(nk, kk, kt))
                pass   # 夜で画面を暗くしない（持ち主 11/29「途中ブラックアウトするのもみにくい」）。日数が上の帯で1つ増えるだけ
        d.rectangle([0, 0, W, 330], fill=(16, 20, 30, 220))
        T.fit_text(d, (W / 2, 105), S["title"], 56, 840, (255, 255, 255, 255))
        cells = [(f"{day}日目", f"{int(hh):02d}:{int(hh % 1 * 60):02d}"), (f"{km:.0f} km", T.tr("歩いた道のり", "walked")), (f"{min(53, max(0, si - 0 if km < TOTAL_KM else 53))} / 53", T.tr("宿場", "post towns"))]
        for j, (big, small) in enumerate(cells):
            x = 220 + j * 320; nl = j == 0 and any(0 <= t - float(np.interp(nk, kk, kt)) < .6 for nk in NIGHTS)   # 日が変わった瞬間だけ、日数を明るく
            d.text((x, 215), big, font=T.fnt(62 if nl else 54), fill=(255, 255, 255, 255) if nl else (255, 226, 120, 255), anchor="mm"); d.text((x, 280), small, font=T.fnt(30, False), fill=(210, 214, 226, 255), anchor="mm")
        t0, k = cur_line(t)
        if k == "rule":                                                                       # 決まり
            a = min(1, (t - t0) / .3); d.rounded_rectangle([150, 1000, 930, 1330], 30, fill=(16, 20, 30, int(225 * a)))   # 経路（画面のまん中より上）にかけない
            for j, r in enumerate(S["rules"]): d.text((190, 1065 + j * 100), "・" + r, font=T.fnt(52), fill=(255, 255, 255, int(255 * a)), anchor="lm")
        if t >= T_GOAL + .3:                                                                  # 着いた
            a = T.sstep(T_GOAL + .3, T_GOAL + .9, t); d.rounded_rectangle([250, 370, 830, 640], 34, fill=(16, 20, 30, int(225 * a)))   # 経路より上の、空いた所に
            d.text((W / 2, 465), f"{ARRIVE_DAY}日目", font=T.fnt(130), fill=(255, 226, 120, int(255 * a)), anchor="mm"); d.text((W / 2, 590), T.tr("492km・宿場53", "492 km, 53 post towns"), font=T.fnt(48), fill=(255, 255, 255, int(255 * a)), anchor="mm")
        if k and k != "rule":                                                                 # テロップ（話している間はずっと）。決まりの札を出している間は、同じ内容をだぶらせない（持ち主 11/29）
            s = L[k]["say"]; ls = []; cur = ""
            import budoux; parts = budoux.load_default_japanese_parser().parse(s)
            for p_ in parts:
                if T.fnt(58).getlength(cur + p_) > 820 and cur: ls.append(cur); cur = p_
                else: cur += p_
            ls.append(cur)
            tY = 1170
            for j, ln in enumerate(ls): T.fit_text(d, (W / 2, tY + (j - (len(ls) - 1) / 2) * 76), ln, 58, 840, (255, 255, 255, 255)) if False else d.text((W / 2, tY + (j - (len(ls) - 1) / 2) * 76), ln, font=T.fnt(58), fill=(255, 255, 255, 255), anchor="mm", stroke_width=7, stroke_fill=(20, 20, 20, 255))
        face = L[k]["face"] if k else "通常"; mo = 0
        if k: e = env[k]; q = int((t - t0) * FPS); mo = 1 if q < len(e) and e[q] > .03 else 0
        z = zunda(face, 560, mo); im.alpha_composite(z, (110, H - z.height + 30))
        g = min(T.sstep(0, .2, t), 1 - T.sstep(DUR - .5, DUR, t)); arr = np.asarray(im.convert("RGB"))
        return arr if g >= .999 else (arr.astype(np.float32) * g).astype(np.uint8)
    if stills:
        os.makedirs("build_tabi", exist_ok=True); ts = [1.0, T_GO - .5, T_GO + 2, float(np.interp(CUM[IDX["箱根"]] + 1, kk, kt)), float(np.interp(CUM[IDX["島田"]] + 2, kk, kt)), float(np.interp(CUM[IDX["宮"]] + 6, kk, kt)), T_GOAL + 1.5, DUR - 1]
        ims = [Image.fromarray(make_frame(int(x * FPS))).resize((270, 480)) for x in ts]; sh = Image.new("RGB", (270 * 4, 960)); [sh.paste(m, (270 * (i % 4), 480 * (i // 4))) for i, m in enumerate(ims)]; sh.save("build_tabi/sheet.jpg")
        print("長さ", round(DUR, 1), "出発", round(T_GO, 1), "到着", round(T_GOAL, 1)); return
    N_ = int(SR * DUR); st = np.zeros((N_, 2), np.float32)
    for (t0, k) in items:
        x, sr = V[k]; from scipy.signal import resample_poly; y = resample_poly(x, SR, sr).astype(np.float32) * .9; a = int(t0 * SR); n = min(len(y), N_ - a); st[a:a + n] += y[:n, None]
    for i in range(1, len(ST)):                                                               # 宿場を通るたびに小さく「ぽん」
        tp = float(np.interp(CUM[i], kk, kt)); x = K.knock(72 + (i % 5) * 2, .4, "wood", i % 7) * .10; a = int(tp * SR); n = min(len(x), N_ - a)
        if 0 <= a < N_: st[a:a + n] += x[:n, None]
    for nk in NIGHTS:
        tn = float(np.interp(nk, kk, kt)); x = K.bell(84, .5) * .07; a = int(tn * SR); n = min(len(x), N_ - a)
        if 0 <= a < N_: st[a:a + n] += x[:n, None]
    for q, m in enumerate((60, 64, 67, 72)): x = K.bell(m + 12, .8) * .14; a = int((T_GOAL + .3 + q * .06) * SR); n = min(len(x), N_ - a); st[a:a + n] += x[:n, None]
    prog = [(48, 52, 55), (45, 48, 52), (41, 45, 48), (43, 47, 50)]; pad = K.pad(prog, 2.0, DUR, .025)[:N_]; st += pad[:, None]
    st = K.room(st, .06, .6); st /= np.abs(st).max() + 1e-9; st *= .9
    os.makedirs("build_tabi", exist_ok=True)
    with wave.open("build_tabi/a.wav", "wb") as w_: w_.setnchannels(2); w_.setsampwidth(2); w_.setframerate(SR); w_.writeframes((st * 32767).astype(np.int16).tobytes())
    out = f"output/tabi_{os.path.splitext(os.path.basename(spec))[0]}.mp4"; tmp = out + ".v.mp4"
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264", "-crf", "19", "-preset", "veryfast", "-pix_fmt", "yuv420p", tmp], stdin=subprocess.PIPE)
    for fi in range(NF): p.stdin.write(np.ascontiguousarray(make_frame(fi)).tobytes())
    p.stdin.close(); p.wait(); subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", tmp, "-i", "build_tabi/a.wav", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", out], check=True); os.remove(tmp); print(out, round(DUR, 1))

if __name__ == "__main__" and sys.argv[1:] and sys.argv[1].endswith(".json"):
    if "--skip-check" not in sys.argv:                                                         # 台本チェック（持ち主 11/29「常にスキルは通してね」）
        S_ = json.load(open(sys.argv[1])); tmpj = "build_tabi/_check.json"; os.makedirs("build_tabi", exist_ok=True)
        json.dump({"voice": S_["voice"], "read": S_["read"], "chapters": [{"lines": [l["say"] for l in S_["lines"]]}]}, open(tmpj, "w"), ensure_ascii=False)
        sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "jacheck")); import check as JC
        if JC.run(tmpj, yomi=True): sys.exit("台本チェックを通っていない")
    render(sys.argv[1], stills="stills" in sys.argv)
