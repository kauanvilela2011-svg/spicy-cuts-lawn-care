#!/usr/bin/env bash
# Renders the hero film: four parallax plates composited with an optically
# smooth camera drift, then a supersampled 1080p master.
set -euo pipefail

cd "$(dirname "$0")/.."

T=16            # loop length in seconds
FPS=30
CW=2560         # camera window
CH=1440
OW=1920         # delivered frame
OH=1080

mkdir -p build/out assets/media

echo "→ drawing the plates"
python3 build/make-scene.py

echo "→ rasterising"
for layer in sky far mid near; do
  rsvg-convert -w 3200 -h 1800 -o "build/out/${layer}.png" "build/out/${layer}.svg"
done

echo "→ compositing ${T}s @ ${FPS}fps"
# Every displacement is a full-period sine, so frame 0 and the frame after the
# last one are identical: the loop is seamless by construction rather than by
# crossfading. Amplitudes rise per layer to fake real camera parallax.
PAN="2*PI*t/${T}"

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
[a2]crop=w='trunc((${CW}-92*sin(${PAN}+0.9))/2)*2':h='trunc((${CH}-52*sin(${PAN}+0.9))/2)*2':x='(iw-ow)/2':y='(ih-oh)/2',\
scale=${OW}:${OH}:flags=lanczos+accurate_rnd+full_chroma_int,\
eq=contrast=1.06:saturation=1.05:gamma=1.01,\
vignette=angle=PI/4.6,\
noise=alls=4:allf=t+u,\
format=yuv420p[v]" \
  -map "[v]" -t "$T" -r "$FPS" \
  -c:v libx264 -preset slow -crf 26 -profile:v high -level 4.1 \
  -pix_fmt yuv420p -movflags +faststart -an \
  assets/media/hero.mp4

echo "→ poster + light variant"
ffmpeg -y -loglevel error -i assets/media/hero.mp4 -frames:v 1 -q:v 4 \
  assets/media/hero-poster.jpg
ffmpeg -y -loglevel error -i assets/media/hero.mp4 \
  -vf "scale=1280:720:flags=lanczos" \
  -c:v libx264 -preset slow -crf 28 -profile:v high -pix_fmt yuv420p \
  -movflags +faststart -an assets/media/hero-720.mp4

ls -lh assets/media/
