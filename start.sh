#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}"

if [[ $# == 0 ]]; then
  printf '\nNeuroSLM Lab\n  1  Start API + UI and open browser\n  2  Start API only\n  3  Start UI and open browser\n  4  Install dependencies\n  5  Verify setup and run checks\n  6  Download models\n  7  Rebuild graph\n  8  Show local models\n  9  Check mentor data\n  0  Exit\n'
  read -rp "Choose an option: " choice
  set -- "$choice"
fi
case "$1" in
  1|all) action=all ;;
  2|api) action=api ;;
  3|ui) action=ui ;;
  4|setup)
    uv sync --locked --extra ml --extra export --system-certs
    npm --prefix web ci
    mkdir -p models adapters runs datasets
    echo "Dependencies installed. Use ./start.sh all when ready."
    exit ;;
  5|check) action=check ;;
  6) read -rp "e4b, 12b, e2b or all: " model; set -- download "$model"; action=download ;;
  7|graph) action=graph ;;
  8|status) action=status ;;
  9|data) action=data; [[ $# -gt 1 ]] || set -- data check ;;
  benchmark|pipeline) action=$1 ;;
  download) action=download ;;
  0|exit) exit ;;
  *) echo "Usage: ./start.sh [all|api|ui|setup|check|download MODEL|graph|status|data ...|benchmark ...|pipeline ...]" >&2; exit 2 ;;
esac
shift
python_bin=.venv/Scripts/python.exe
[[ -f "$python_bin" ]] || python_bin=.venv/bin/python
if [[ ! -f "$python_bin" ]]; then echo "Run ./start.sh setup first." >&2; exit 1; fi
case "$action" in
  all|ui|api) exec "$python_bin" -m lab.launch "$action" "$@" ;;
  download|graph) exec "$python_bin" -m "lab.$action" "$@" ;;
  data|benchmark) exec "$python_bin" -m "lab.$action" "$@" ;;
  pipeline) exec "$python_bin" -m lab.experiment "$@" ;;
  status) exec "$python_bin" -m lab.launch status ;;
  check)
    uv lock --check
    "$python_bin" -m lab.launch status
    "$python_bin" -m lab.data check
    "$python_bin" -m ruff check lab tests
    "$python_bin" -m pytest -q
    npm --prefix web test
    npm --prefix web run build ;;
esac
