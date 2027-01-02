# サチのリール用：ずんだもん（ツンツン）。高さはノーマルの平均より少し上にそろえる
import json, os, math
from voicevox_core.blocking import Synthesizer, Onnxruntime, OpenJtalk, VoiceModelFile
A, ORT = "vv_assets", "1.17.3"
ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-{ORT}/lib/libvoicevox_onnxruntime.so.{ORT}")
s = Synthesizer(ort, OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
with VoiceModelFile.open(f"{A}/0.vvm") as m: s.load_voice_model(m)
os.makedirs("out", exist_ok=True); kana = {}
L = json.load(open("lines.json", encoding="utf-8"))
def q_(v, st): return s.create_audio_query_from_kana(v["k"], style_id=st) if v.get("k") else s.create_audio_query(v["y"], style_id=st)
def mean(st):
    p = [m.pitch for v in L.values() for a in q_(v, st).accent_phrases for m in a.moras if m.pitch > 0]
    return sum(p) / len(p)
m3, m7 = mean(3), mean(7)
sc = math.log2((m3 + 0.06) / m7)
kana["_"] = f"normal {math.exp(m3):.0f}Hz tsun {math.exp(m7):.0f}Hz scale {sc:.3f}"
for k, v in L.items():
    st = v.get('s', 7)  # 3=ノーマル（穏やか） 7=ツンツン
    q = q_(v, st)
    q.speed_scale, q.pitch_scale, q.intonation_scale = v.get('sp', 1.05), sc if st == 7 else math.log2((m3 + 0.06) / m3), 1.1
    q.pre_phoneme_length = q.post_phoneme_length = 0.05
    kana[k] = q.kana
    open(f"out/{k}.wav", "wb").write(s.synthesis(q, style_id=st))
json.dump(kana, open("out/kana.json", "w"), ensure_ascii=False, indent=0)
