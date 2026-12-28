#!/usr/bin/env bash
# Idempotent setup for Ubuntu/Debian. Installs only free, open-licensed components.
set -euo pipefail
cd "$(dirname "$0")"
command -v fluidsynth >/dev/null && [ -f /usr/share/sounds/sf2/FluidR3_GM.sf2 ] || { apt-get update -q; apt-get install -y -q fluidsynth fluid-soundfont-gm ffmpeg; }
[ -d .venv ] || uv venv -p 3.12 .venv
uv pip install -q -p .venv/bin/python -r requirements.txt
mkdir -p models remotion/public
get() { [ -s "models/$1" ] || { curl -fsSL --retry 3 -o "models/$1.part" "$2" && mv "models/$1.part" "models/$1"; }; }
R=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
get kokoro-v1.0.onnx $R/kokoro-v1.0.onnx & get voices-v1.0.bin $R/voices-v1.0.bin &
get depth_anything_v2_small.onnx https://huggingface.co/onnx-community/depth-anything-v2-small/resolve/main/onnx/model.onnx & wait
.venv/bin/python -c "from faster_whisper import WhisperModel; WhisperModel('base.en', device='cpu', compute_type='int8', download_root='models/whisper')"
(cd remotion && npm ci --no-audit --no-fund)
echo "Ready. Test with: ./studio.sh all _demo --draft"
