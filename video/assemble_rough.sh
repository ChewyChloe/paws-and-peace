#!/bin/bash
# rough cut: composite at 12 fps (3D rendered every 2nd frame), encode 1280x720 @24fps
cd /home/user/ccp-demo/video
rm -rf comp_rough && node render_video.js comp_rough 12 640 2 0 180 > comp_rough.log 2>&1
ffmpeg -y -loglevel error -framerate 12 -i comp_rough/f_%05d.jpg -vf "scale=1280:720:flags=lanczos,fps=24" -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart /home/user/ccp-demo/demo_rough_v1.mp4
ls -la /home/user/ccp-demo/demo_rough_v1.mp4
