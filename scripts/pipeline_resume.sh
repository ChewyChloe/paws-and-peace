#!/bin/bash
B=/opt/blender/blender-4.5.3-linux-x64/blender; cd /home/user/ccp-demo; L=video/pipeline_v2.log
echo "$(date +%T) RESUME rebuild (far side buildings)" >> $L
python3 /opt/blender/bmcp.py scripts/v2_build_save.py | grep -E "==|  \(|saved|ERROR|GROUNDFIX|CATSINK" >> $L
if grep -q "Dirty clip pairs: [1-9]\|Clean clip pairs: [1-9]\|ERROR\|after 0\.0[1-9]\|after 0\.00[3-9]\|float max 0\.0[2-9]\|float max 0\.[1-9]" <(tail -16 $L); then echo "$(date +%T) STOP: clipping or error" >> $L; exit 1; fi
$B -b scene.blend -S Dirty -P scripts/shots_v2.py 2>&1 | grep -E "v2 shots|Error" >> $L
for S in Dirty Clean; do $B -b shots_v2.blend -S $S -P scripts/compute_tracks_v2.py -- $S 2>&1 | grep -cE "^track" >> $L; done
python3 -c "import json;d=json.load(open('video/shots_v2.json'));open('video/ui/data_v2.js','w').write('window.DATA='+json.dumps(d)+';')"
for sh in "A1 Dirty" "A2 Dirty" "A3 Dirty" "B2 Dirty" "E1 Dirty" "E2 Dirty" "E3 Dirty" "Gd Dirty" "G Clean" "H Clean" "D Dirty"; do
  set -- $sh; rm -rf video/shots/$1_640; echo "$(date +%T) render $1" >> $L
  $B -b shots_v2.blend -S $2 -P scripts/render_shot_v2.py -- $1 640 6 2 > video/log_$1.txt 2>&1
  echo "$(date +%T) done $1 $(ls video/shots/$1_640 2>/dev/null | wc -l)" >> $L
done
echo "$(date +%T) composite" >> $L
cd video && rm -rf comp_v2 && OVERLAY=overlay_v2.html node render_video.js comp_v2 12 640 2 0 180 > comp_v2.log 2>&1
ffmpeg -y -loglevel error -framerate 12 -i comp_v2/f_%05d.jpg -vf "scale=1280:720:flags=lanczos,fps=24" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart /home/user/ccp-demo/demo_v1_nosub.mp4
echo "$(date +%T) ALLDONE $(ls -la /home/user/ccp-demo/demo_v1_nosub.mp4)" >> $L
