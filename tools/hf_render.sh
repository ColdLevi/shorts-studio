#!/usr/bin/env bash
# Renders a project with HyperFrames when it is asked for and able to; otherwise leaves the job to Remotion.
#   bash tools/hf_render.sh <project-id>
# Asked for by: timeline style.renderer, else the STUDIO_RENDERER variable, else Remotion.
# Success writes remotion/out/short.mp4 and exits 0. Any other result exits non-zero and writes job/hf_fallback.txt
# only when HyperFrames was asked for.
set -u
PID="$1"
VERSION="${HYPERFRAMES_VERSION:-0.9.63}"
export HYPERFRAMES_NO_TELEMETRY=1
rm -f job/hf_fallback.txt
WANT=$(python3 -c "import json,os,sys
s=json.load(open('media/projects/'+sys.argv[1]+'/timeline.json')).get('style') or {}
print(str(s.get('renderer') or os.getenv('STUDIO_RENDERER') or 'remotion').strip().lower())" "$PID") || exit 2
if [ "$WANT" != "hyperframes" ]; then echo "renderer: remotion"; exit 10; fi
fall() { mkdir -p job; echo "$1" > job/hf_fallback.txt; echo "::warning::HyperFrames not used: $1"; exit 3; }
WHY=$(python3 tools/hf_build.py "$PID" --check) || fall "$WHY"
python3 tools/hf_build.py "$PID" --captions project || fall "the composition could not be built (see the log)"
mkdir -p remotion/out
rm -f remotion/out/short.mp4
( cd job/hf && npx --yes "hyperframes@$VERSION" browser ensure && npx --yes "hyperframes@$VERSION" render --output ../../remotion/out/short.mp4 --quality high --workers 2 ) || { rm -f remotion/out/short.mp4; fall "the render failed (see the log)"; }
[ -s remotion/out/short.mp4 ] || fall "the render produced no video"
echo "renderer: hyperframes"
