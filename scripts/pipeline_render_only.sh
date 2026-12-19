#!/bin/bash
# resume after a container restart: shots_v2.blend is current, so skip the rebuild and render what is missing
B=/opt/blender/blender-4.5.3-linux-x64/blender; cd /home/user/ccp-demo; L=video/pipeline_v2.log
echo "$(date +%T) RESUME render-only after container restart" >> $L
for sh in "E2 Dirty" "E3 Dirty" "Gd Dirty" "G Clean" "H Clean" "D Dirty"; do
  set -- $sh; rm -rf video/shots/$1_640; echo "$(date +%T) render $1" >> $L
  $B -b shots_v2.blend -S $2 -P scripts/render_shot_v2.py -- $1 640 6 2 > video/log_$1.txt 2>&1
  echo "$(date +%T) done $1 $(ls video/shots/$1_640 2>/dev/null | wc -l)" >> $L
done
echo "$(date +%T) composite" >> $L
cd video && rm -rf comp_v2 && OVERLAY=overlay_v2.html node render_video.js comp_v2 12 640 2 0 180 > comp_v2.log 2>&1
ffmpeg -y -loglevel error -framerate 12 -i comp_v2/f_%05d.jpg -vf "scale=1280:720:flags=lanczos,fps=24" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart /home/user/ccp-demo/demo_v1_nosub.mp4
echo "$(date +%T) ALLDONE $(ls -la /home/user/ccp-demo/demo_v1_nosub.mp4)" >> $L
