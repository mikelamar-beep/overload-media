#!/usr/bin/env bash
# Downloads free Mixkit clips by id and makes a 4-frame contact strip of each: bash grab.sh ID [ID...]
# Find ids on https://mixkit.co/free-stock-video/<topic>/ (the number at the end of each clip's link).
S=${HS_STOCK:-/tmp/hslists/stock}; mkdir -p "$S/strips"
for i in "$@"; do f="$S/$i.mp4"
  [ -s "$f" ] || for q in 1080 720 360; do curl -fsS --max-time 120 -o "$f" "https://assets.mixkit.co/videos/$i/$i-$q.mp4" 2>/dev/null && break; done
  [ -s "$f" ] || { rm -f "$f"; echo "$i missing"; continue; }
  d=$(ffprobe -v error -show_entries format=duration -of csv=p=0 "$f")
  ffmpeg -v error -y -i "$f" -vf "fps=4/$d,scale=-2:240,tile=4x1" -frames:v 1 "$S/strips/$i.jpg"; echo "$i ${d}s"; done
