# ジオラマでわかる世界史：作り方
題材を変えるときは <名前>.json と <名前>.js だけを作る。部品（lib.js）と道具はそのまま使う。

| ファイル | 中身 |
|---|---|
| berlin.json | 台本、字幕、英字、声。ここから長さが決まる |
| berlin.js | 場面の組み立て、カメラの位置（path の表）、物の動き、音の合図（cue） |
| lib.js | 部品。家7種、公共3種、人9種、車3種、木3種、街灯、旗、札、矢印、柵、壁、遮断機、地形図。描画と被写界深度もここ |
| data/maps.json | ドイツの占領地区、ヨーロッパ、ベルリンの地区（make_maps.py で作る） |
| data/berlin_tl.json | 声から作った時刻表。berlin.srt が字幕 |

手順：
1. `python3 nazo/diorama/voice.py berlin`（声、時刻表、字幕）
2. `python3 nazo/diorama/make_fonts.py`（使う文字だけの書体。文字を変えたら毎回）
3. `node nazo/diorama/render.js berlin 3 stills 1,5,10 出力先`（下見）
4. `node nazo/diorama/render.js berlin 1 cues 合図.json` → `python3 nazo/diorama/audio.py berlin 合図.json 出力先`（声、曲、効果音、混ぜた音）
5. `gh workflow run orch.yml --ref kaizo3d-fridge -f scr=dio_berlin -f z=12 -f nf=<長さ×30>` → `SINCE=<始めた時刻> bash tools/dio_get.sh berlin <コマ数> <音> <出力>`
6. サムネは data/berlin_thumb.json でカメラを決め、render.js の thumb → thumb.py

気をつけること：カメラの表は行きすぎない補間。看板は画面の右20%と下30%に置かない。最後の場面は冒頭と同じ morning() を負の時刻で動かして先頭へつなぐ。
地図の元：Natural Earth（パブリックドメイン）、ベルリンの地区は click_that_hood の berlin.geojson。
