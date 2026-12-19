#!/usr/bin/env bash
# Final V3 renders, one fresh Blender per shot. Safe to re-run: finished frames are skipped.
# Usage (from the repo root): bash "projects/backyard pool/v3/render_all.sh" [shot ...]
set -u
B="${BLENDER:-/c/Program Files/Blender Foundation/Blender 5.3/blender.exe}"
P="projects/backyard pool"
LOG="$P/work/v3/render-logs"
mkdir -p "$LOG"
SHOTS=("$@")
[ ${#SHOTS[@]} -eq 0 ] && SHOTS=(e09x night tarp wood gravel bars rust cage bake cure paint chlorine save)
for s in "${SHOTS[@]}"; do
  echo "$(date +%T) start $s"
  case "$s" in
    e09x)   # sunny "Everything works." lead-in for the storm scene: V1 E09 held past its end
      "$B" --factory-startup -b --python-exit-code 1 -P blender/render_project.py -- "$P" E09-return_jets \
        --anim --start 86 --end 142 --resume --width 1080 --samples 38 --blur --out "$P/work/v3/extend" > "$LOG/$s.log" 2>&1 ;;
    night)  # the pilot reveal re-lit at night
      "$B" --factory-startup -b --python-exit-code 1 -P "$P/blender/direct.py" -- --shot wide --time night \
        --frame 1 --end 150 --resume --width 1080 --samples 38 --blur --out "$P/work/v3/extend" --name night-reveal > "$LOG/$s.log" 2>&1 ;;
    *)      # new V3 shots: the engine queue (resumes, drops half-written frames)
      python blender/tools/render_queue.py "$P/v3" "$s" --out "$P/work/v3" ;;
  esac
  echo "$(date +%T) done $s exit=$?"
done
