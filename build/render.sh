#!/usr/bin/env bash
# Renders the hero film: four parallax plates composited with an optically
# smooth camera drift, then a supersampled 1080p master.
# Plates are drawn at 3200x1800 and filmed through a 2560x1440 window; the
# master is encoded at 1920x1080, so the result is downsampled, never blown up.
set -euo pipefail

cd "$(dirname "$0")/.."

T=16            # loop length in seconds
FPS=30
CW=2560         # camera window
CH=1440
OW=1920         # delivered frame
OH=1080

mkdir -p build/out assets/media build/preview

echo "== step 1: drawing the plates"
python3 build/make-scene.py
ls -l build/out

echo "== step 2: rasterising"
for layer in sky far mid near; do
  rsvg-convert -w 3200 -h 1800 -o "build/out/${layer}.png" "build/out/${layer}.svg"
  echo "   ${layer}.png ok"
done

echo "== step 3: small previews, for review"
for layer in sky far mid near; do
  ffmpeg -y -loglevel error -i "build/out/${layer}.png" -vf scale=760:-1 -q:v 4 "build/preview/${layer}.jpg"
done
ffmpeg -y -loglevel error -i build/out/sky.png -i build/out/far.png \
  -i build/out/mid.png -i build/out/near.png \
  -filter_complex "[0:v][1:v]overlay=0:0[a];[a][2:v]overlay=0:0[b];[b][3:v]overlay=0:0,scale=760:-1" \
  -frames:v 1 -q:v 4 build/preview/flat.jpg

echo "== step 4: compositing ${T}s @ ${FPS}fps"
PAN="2*PI*t/${T}"
FRAMES=$((T * FPS))

ffmpeg -y -loglevel error -stats \
  -loop 1 -framerate "$FPS" -t "$T" -i build/out/sky.png \
  -loop 1 -framerate "$FPS" -t "$T" -i build/out/far.png \
  -loop 1 -framerate "$FPS" -t "$T" -i build/out/mid.png \
  -loop 1 -framerate "$FPS" -t "$T" -i build/out/near.png \
  -filter_complex "\
[0:v]crop=${CW}:${CH}:320+42*sin(${PAN}):180+10*sin(${PAN}),format=rgba[s];\
[1:v]crop=${CW}:${CH}:320+96*sin(${PAN}):180+20*sin(${PAN}),format=rgba[f];\
[2:v]crop=${CW}:${CH}:320+158*sin(${PAN}):180+34*sin(${PAN}),format=rgba[m];\
[3:v]crop=${CW}:${CH}:320+232*sin(${PAN}):180+52*sin(${PAN}),format=rgba[n];\
[s][f]overlay=0:0:format=auto[a0];\
[a0][m]overlay=0:0:format=auto[a1];\
[a1][n]overlay=0:0:format=auto[a2];\
[a2]zoompan=z='1.008+0.008*sin(2*PI*on/${FRAMES}+0.9)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=${CW}x${CH}:fps=${FPS},\
scale=${OW}:${OH}:flags=lanczos+accurate_rnd+full_chroma_int,\
eq=contrast=1.07:saturation=1.06:gamma=1.01,\
vignette=angle=PI/4.6,\
noise=alls=4:allf=t+u,\
format=yuv420p[v]" \
  -map "[v]" -t "$T" -r "$FPS" \
  -c:v libx264 -preset slow -crf 26 -profile:v high -level 4.1 \
  -pix_fmt yuv420p -movflags +faststart -an \
  assets/media/hero.mp4

echo "== step 5: poster + light variant"
ffmpeg -y -loglevel error -i assets/media/hero.mp4 -frames:v 1 -q:v 4 \
  assets/media/hero-poster.jpg
ffmpeg -y -loglevel error -i assets/media/hero.mp4 \
  -vf "scale=1280:720:flags=lanczos" \
  -c:v libx264 -preset slow -crf 28 -profile:v high -pix_fmt yuv420p \
  -movflags +faststart -an assets/media/hero-720.mp4

ls -lh assets/media/
echo "== done"
