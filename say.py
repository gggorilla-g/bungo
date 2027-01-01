# サチのリール用：ずんだもん（ノーマル）でセリフを1行ずつ wav にする
import json, os
from voicevox_core.blocking import Synthesizer, Onnxruntime, OpenJtalk, VoiceModelFile
A, ORT, ST = "vv_assets", "1.17.3", 3
ort = Onnxruntime.load_once(filename=f"{A}/voicevox_onnxruntime-linux-x64-{ORT}/lib/libvoicevox_onnxruntime.so.{ORT}")
s = Synthesizer(ort, OpenJtalk(f"{A}/open_jtalk_dic_utf_8-1.11"))
with VoiceModelFile.open(f"{A}/0.vvm") as m: s.load_voice_model(m)
os.makedirs("out", exist_ok=True); kana = {}
for k, v in json.load(open("lines.json", encoding="utf-8")).items():
    ST = 7; q = s.create_audio_query_from_kana(v['k'], style_id=ST) if v.get('k') else s.create_audio_query(v['y'], style_id=ST)
    q.speed_scale, q.pitch_scale, q.intonation_scale = 1.03, -0.02, 1.05
    q.pre_phoneme_length = q.post_phoneme_length = 0.05
    kana[k] = q.kana
    open(f"out/{k}.wav", "wb").write(s.synthesis(q, style_id=ST))
json.dump(kana, open("out/kana.json", "w"), ensure_ascii=False, indent=0)
