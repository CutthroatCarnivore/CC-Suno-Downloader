#!/bin/zsh
set -e
cd "$(dirname "$0")/DeepAnalysis"
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
mkdir -p cache models
export HF_HOME="$PWD/cache/huggingface"
export TORCH_HOME="$PWD/cache/torch"
python3.11 -m venv .venv
.venv/bin/python -m pip install numpy audiobox-aesthetics requests
if [ ! -f models/audiobox-checkpoint.pt ]; then
  curl -fL --retry 2 --connect-timeout 15 'https://huggingface.co/facebook/audiobox-aesthetics/resolve/main/checkpoint.pt' -o models/audiobox-checkpoint.pt.part
  test "$(stat -f %z models/audiobox-checkpoint.pt.part)" = 415520834
  mv models/audiobox-checkpoint.pt.part models/audiobox-checkpoint.pt
fi
.venv/bin/python -c 'from audiobox_aesthetics.infer import initialize_predictor; print("Audiobox import OK")'
echo 'Setup complete. Optional vocal setup is documented in README.'
