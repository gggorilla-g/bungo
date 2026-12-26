#!/bin/bash
# 手分けした80本を集めてつなぐ。コマ数が足りない本はここで描き直し、全部そろうまで動画を作らない
# bash tools/orch_get.sh <出力.mp4> <1本のコマ数> <fps> [Z] [ST]
cd /home/claude/bungo; O=$1; N=$2; F=$3; S=${SCR:-orch}; WAV=${WAV:-build_orch/b.wav}; export NOLAB=1 Z=${4:-1} ST=${5:-1}; NF=${NF:-3840}; F0=${F0:-0}; export NF F0; mkdir -p one_dl
for p in $(seq 0 19); do git fetch -q --depth 1 origin out-orch-$p; [ $(git log -1 --format=%ct FETCH_HEAD) -ge ${SINCE:?書き出しを始めた時刻（秒）を渡す} ] || { echo "$p 番が古い版のまま。止める"; exit 1; }; git show FETCH_HEAD:v.enc > one_dl/v.enc; git show FETCH_HEAD:k.enc > one_dl/k.enc; openssl pkeyutl -decrypt -inkey ~/.keys/onj.pem -in one_dl/k.enc -out one_dl/k.txt; openssl enc -d -aes-256-cbc -pbkdf2 -in one_dl/v.enc -pass file:one_dl/k.txt | tar xf - -C one_dl; done; rm -f one_dl/v.enc one_dl/k.*
want() { python3 -c "k=int('$1');print(len(range($NF*k//80,$NF*(k+1)//80,${ST%.*})))"; }
cnt() { ffprobe -v error -count_packets -show_entries stream=nb_read_packets -of csv=p=0 "$1" 2>/dev/null | tail -1; }
for k in $(seq -w 0 79); do [ "$(cnt one_dl/o/$k.mp4)" = $(want $k) ] || { rm -f one_dl/o/$k.mp4; echo $((10#$k)); }; done > /tmp/miss.txt; echo "足りない本: $(tr '\n' ' ' < /tmp/miss.txt)"
xargs -a /tmp/miss.txt -P2 -I{} sh -c 'python3 tools/'$S'.py part $(($F0+$NF*{}/80)) $(($F0+$NF*({}+1)/80)) one_dl/o/$(printf %02d {}).mp4'
for k in $(seq -w 0 79); do [ "$(cnt one_dl/o/$k.mp4)" = $(want $k) ] || { echo "まだ足りない $k。動画は作らない"; exit 1; }; echo "file '$PWD/one_dl/o/$k.mp4'"; done > /tmp/l.txt
grep -q まだ /tmp/l.txt && { cat /tmp/l.txt | tail -1; exit 1; }
ffmpeg -v error -y -f concat -safe 0 -i /tmp/l.txt -i $WAV -r $F -c:v libx264 -preset medium -crf ${CRF:-20} -pix_fmt yuv420p -c:a aac -b:a 256k -t $(python3 -c "print($NF/60)") -movflags +faststart /tmp/orch_out.mp4
[ "$(ffprobe -v error -select_streams v -show_entries stream=nb_frames -of csv=p=0 /tmp/orch_out.mp4)" = $((NF*F/60)) ] && mv /tmp/orch_out.mp4 "$O" && echo "できた $O $((NF*F/60))コマ" || { echo コマ数がちがう; exit 1; }
