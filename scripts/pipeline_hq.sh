#!/bin/bash
# high-quality pass: 3D at 1280x720 (10 spp, every 2nd frame as in the approved cut), UI at 1920x1080. Resumable.
B=/opt/blender/blender-4.5.3-linux-x64/blender; cd /home/user/ccp-demo; L=video/pipeline_hq.log
echo "$(date +%T) HQ start" >> $L
for sh in "A1 Dirty" "A2 Dirty" "A3 Dirty" "B1 Dirty" "B2 Dirty" "B3 Dirty" "E1 Dirty" "E2 Dirty" "E3 Dirty" "Gd Dirty" "G Clean" "H Clean" "C Dirty" "D Dirty"; do
  set -- $sh
  n=$(python3 -c "import json;s=[x for x in json.load(open('video/shots_v2.json'))['shots'] if x['id']=='$1'][0];print(len(range(s['f0'],s['f1']+1,2)))")
  have=$(find video/shots/$1_1280 -name 'f_*.jpg' -size +1k 2>/dev/null | wc -l)
  if [ "$have" -ge "$n" ]; then continue; fi
  find video/shots/$1_1280 -name 'f_*.jpg' -size -1k -delete 2>/dev/null
  echo "$(date +%T) render $1 ($have/$n)" >> $L
  $B -b shots_v2.blend -S $2 -P scripts/render_shot_v2.py -- $1 1280 10 2 > video/log_hq_$1.txt 2>&1
  echo "$(date +%T) done $1 $(ls video/shots/$1_1280 | wc -l)" >> $L
done
echo "$(date +%T) composite" >> $L
cd video && rm -rf comp_hq && OVERLAY=overlay_v2.html node render_video.js comp_hq 12 1280 2 0 180 > comp_hq.log 2>&1
ffmpeg -y -loglevel error -framerate 12 -i comp_hq/f_%05d.jpg -vf "fps=24" -c:v libx264 -preset slow -crf 16 -pix_fmt yuv420p -movflags +faststart /home/user/ccp-demo/demo_v1_nosub_1080p.mp4
echo "$(date +%T) ALLDONE $(ls -la /home/user/ccp-demo/demo_v1_nosub_1080p.mp4)" >> $L
