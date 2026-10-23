#!/bin/bash
# Renders every palette x track combination into studio/renders/.  usage: ./render_matrix.sh "red electric" "836 412 445 190"
cd "$(dirname "$0")"
mkdir -p renders
for pal in $1; do
  for id in $2; do
    slug=$(python3 -c "import json;print(json.load(open('tracks.json'))['$id']['title'].lower().replace(' ','-').replace(\"'\",''))")
    out="renders/${pal}-${id}-${slug}.mp4"
    PALETTE=$pal TRACK=$id python3 gen_website_standout.py > /dev/null || { echo "GEN FAILED $pal $id"; continue; }
    npx -y hyperframes@0.8.189 render -o "$out" 2>&1 | grep -E "rendered in|rror" | sed "s|^|$out: |"
  done
done
echo "MATRIX DONE"
