#!/bin/bash
B=/opt/blender/blender-4.5.3-linux-x64/blender
cd /home/user/ccp-demo
for sh in "S1 Dirty" "S2 Dirty" "S3 Dirty" "S4 Dirty" "S7d Dirty" "S7 Clean" "S8 Clean" "S5 Dirty"; do
  set -- $sh
  echo "$(date +%T) start $1" >> video/rough_progress.log
  $B -b shots.blend -S $2 -P scripts/render_shot.py -- $1 640 6 2 > video/log_$1.txt 2>&1
  echo "$(date +%T) done $1 $(ls video/shots/$1_640 | wc -l) frames" >> video/rough_progress.log
done
echo ALLDONE >> video/rough_progress.log
