#!/usr/bin/env bash
# Idempotent setup for Ubuntu, Debian, or Windows with WSL. Installs only free, open-licensed components.
set -euo pipefail
cd "$(dirname "$0")"
have() { command -v "$1" >/dev/null 2>&1; }
SF=/usr/share/sounds/sf2/FluidR3_GM.sf2
if ! have ffmpeg || ! have fluidsynth || [ ! -f $SF ]; then
  have apt-get || { echo "Needs ffmpeg, fluidsynth and $SF. Automatic install supports Ubuntu, Debian and WSL only."; exit 1; }
  SUDO=""; [ "$(id -u)" = 0 ] || SUDO=sudo
  $SUDO apt-get update -q; $SUDO apt-get install -y -q fluidsynth fluid-soundfont-gm ffmpeg python3-venv
fi
have node && [ "$(node -p 'process.versions.node.split(".")[0]')" -ge 18 ] || { echo "Needs Node.js 18 or newer: https://nodejs.org"; exit 1; }
if have uv; then
  [ -d .venv ] || uv venv -q -p 3.12 .venv
  uv pip install -q -p .venv/bin/python -r requirements.txt
else
  [ -d .venv ] || python3 -m venv .venv
  .venv/bin/python -c 'import sys; sys.exit(sys.version_info < (3, 11))' || { echo "Needs Python 3.11 or newer"; exit 1; }
  .venv/bin/python -m pip install -q -r requirements.txt
fi
mkdir -p models remotion/public
get() { [ -s "models/$1" ] || { curl -fsSL --retry 3 -o "models/$1.part" "$2" && mv "models/$1.part" "models/$1"; } || { echo "Download failed: $1"; return 1; }; }
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get kokoro-v1.0.onnx $R/kokoro-v1.0.onnx & a=$!
get voices-v1.0.bin $R/voices-v1.0.bin & b=$!
get depth_anything_v2_small.onnx https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx & c=$!
wait $a; wait $b; wait $c   # a failed download stops the setup
.venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8', download_root='models/whisper')"
(cd remotion && npm ci --no-audit --no-fund)
echo "Ready. Test with: ./studio.sh all _demo --draft"
