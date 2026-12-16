#!/bin/bash
# playables_build.sh — game/canon_sort.html から YouTube Playables 提出用の1ファイル版を作る（SDK を最初に読む）
set -e; cd "$(dirname "$0")/.."; mkdir -p build_playables docs/play/canon-ball-sort
python3 - <<'PY'
s=open('game/canon_sort.html').read()
s=s.replace('<title>','<script src="https://www.youtube.com/game_api/v1"></script>\n<title>',1)
s='<!doctype html>\n<html lang="ja"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">\n'+s   # スマホで小さく表示されないように
open('build_playables/index.html','w').write(s)
PY
cp build_playables/index.html docs/play/canon-ball-sort/index.html   # GitHub Pages（main の docs）：https://gggorilla-g.github.io/bungo/play/canon-ball-sort/
( cd build_playables && rm -f canon_ball_sort.zip && zip -q canon_ball_sort.zip index.html && ls -la )
