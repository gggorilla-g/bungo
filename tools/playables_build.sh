#!/bin/bash
# playables_build.sh — game/canon_sort.html から YouTube Playables 提出用の1ファイル版を作る（SDK を最初に読む）
set -e; cd "$(dirname "$0")/.."; mkdir -p build_playables
python3 - <<'PY'
s=open('game/canon_sort.html').read()
s=s.replace('<title>','<script src="https://www.youtube.com/game_api/v1"></script>\n<title>',1)
open('build_playables/index.html','w').write(s)
PY
( cd build_playables && rm -f canon_ball_sort.zip && zip -q canon_ball_sort.zip index.html && ls -la )
