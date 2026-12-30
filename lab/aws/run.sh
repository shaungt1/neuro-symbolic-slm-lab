#!/usr/bin/env bash
# Runs on the rented computer. Installs exactly the versions this lab uses, then does one job. See lab/cloud.py.
set -euo pipefail
ml="${LAB_CLOUD:-/opt/ml}"
work="${LAB_WORK:-/tmp/lab}"
mkdir -p "$work" "$ml/checkpoints/state" "$ml/output"
# AWS shows this file as the reason when something goes wrong before Python starts.
trap 'echo "The rented computer could not be prepared (line $LINENO). The log says why" > "$ml/output/failure"' ERR
tar -xzf "$ml/input/data/lab/lab.tar.gz" -C "$work"
cd "$work"
export LAB_CLOUD="$ml" LAB_MODELS="$work/models" LAB_EXPERIMENTS="$work/experiments"
export LAB_STATE="$ml/checkpoints/state" # The savepoints are copied to storage while the job runs.
export PYTHONUTF8=1 HF_HUB_OFFLINE=0 HF_HUB_DISABLE_TELEMETRY=1 HF_HUB_DISABLE_PROGRESS_BARS=1
command -v uv > /dev/null || pip install -q uv==0.12.8
echo "Installing the lab's packages"
uv sync -q --locked --extra ml --python 3.12
exec uv run -q --no-sync python -u -m lab.cloud inside
