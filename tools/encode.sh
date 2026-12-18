#!/bin/sh
set -eu
mkdir -p output
target=output/curve.mp4
set -- -i public/mix.wav -c:a aac -b:a 224k
if [ -n "${TURN:-}" ]; then
  DIR=${DIR:-work/turn}
  target=output/Turn.mp4
  set -- -i public/turn.wav -c:a aac -b:a 224k
elif [ -n "${BEND:-}" ]; then
  target=output/Bend.mp4
  set -- -i public/bend/mix.wav -c:a aac -b:a 224k
elif [ -n "${CLEAN:-}" ]; then
  target=output/clean.mp4
  set -- -an
fi
ffmpeg -v error -y -framerate 30 -i "${DIR:-work/final}/%04d.jpg" "$@" \
 -vf 'scale=in_range=pc:out_range=tv:in_color_matrix=bt601:out_color_matrix=bt709,format=yuv420p' \
 -c:v libx264 -preset fast -crf 15 -colorspace bt709 -color_trc bt709 -color_primaries bt709 \
 -movflags +faststart "$target"
ffmpeg -v error -xerror -i "$target" -f null -
ffprobe -v error -show_entries stream=codec_name,width,height,r_frame_rate,duration,nb_frames "$target"
