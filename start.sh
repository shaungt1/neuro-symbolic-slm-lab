#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
export PYTHONUTF8=1
export HF_HUB_OFFLINE=1
export HF_HUB_DISABLE_TELEMETRY=1
export CUDA_VISIBLE_DEVICES="${CUDA_VISIBLE_DEVICES-0}"

if [[ $# == 0 ]]; then
  printf '\nNeuroSLM Lab\n  1  Start the lab and open the browser\n  2  Start the API only\n  3  Start the UI only\n  4  Install or update dependencies\n  5  Run every check\n  6  Download a model\n  7  Show models on this computer\n  8  Check the data of an experiment\n  0  Exit\n'
  read -rp "Choose an option: " choice
  set -- "$choice"
fi
case "$1" in
  1|all) action=all ;;
  2|api) action=api ;;
  3|ui) action=ui ;;
  4|setup)
    uv sync --locked --extra ml --extra export --extra assistant --system-certs
    npm --prefix web ci
    mkdir -p models runs experiments
    echo "Dependencies installed. Use ./start.sh all when ready."
    exit ;;
  5|check) action=check ;;
  6) read -rp "e4b, 12b, e2b, all, or a Hugging Face name such as Qwen/Qwen3-0.6B: " model; set -- download "$model"; action=download ;;
  7|status) action=status ;;
  8) read -rp "Experiment, for example EXP-001: " key; set -- quality "$key"; action=quality ;;
  search) action=search ;;
  data|quality|benchmark|pipeline|download|formats|experiment|folders|library|verdict|judge|grade|explore|import|originals) action=$1 ;;
  0|exit) exit ;;
  *) echo "Usage: ./start.sh [all|api|ui|setup|check|status|download MODEL|search WORDS|experiment ...|quality EXP-001|benchmark ...|pipeline ...|formats ...|folders ...|originals ...|library ...|verdict TEST TEST|judge ...|grade ...|explore EXP-001|import look OWNER/NAME|import add EXP-001 SET|data ...]" >&2; exit 2 ;;
esac
shift
python_bin=.venv/Scripts/python.exe
[[ -f "$python_bin" ]] || python_bin=.venv/bin/python
if [[ ! -f "$python_bin" ]]; then echo "Run ./start.sh setup first." >&2; exit 1; fi
case "$action" in
  all|ui|api) exec "$python_bin" -m lab.launch "$action" "$@" ;;
  download)
    # A name with a slash is a Hugging Face repository. The others are the lab's pinned Gemma models.
    if [[ "${1-}" == */* ]]; then
      repo=$1; shift
      HF_HUB_OFFLINE=0 exec "$python_bin" -m lab.hub download --repo "$repo" "$@"
    fi
    exec "$python_bin" -m lab.download "$@" ;;
  search) HF_HUB_OFFLINE=0 exec "$python_bin" -m lab.hub search "$*" ;;
  data) [[ $# -gt 0 ]] || set -- check; exec "$python_bin" -m lab.data "$@" ;;
  benchmark|quality) exec "$python_bin" -m "lab.$action" "$@" ;;
  experiment) exec "$python_bin" -m lab.workspace "$@" ;;
  folders) [[ $# -gt 0 ]] || set -- list; exec "$python_bin" -m lab.folders "$@" ;;
  originals) [[ $# -gt 0 ]] || set -- list; exec "$python_bin" -m lab.originals "$@" ;;
  library) [[ $# -gt 0 ]] || set -- list; exec "$python_bin" -m lab.library "$@" ;;
  verdict) exec "$python_bin" -m lab.verdicts "$@" ;;
  judge) exec "$python_bin" -m lab.judges "$@" ;;
  explore) exec "$python_bin" -m lab.explore "$@" ;;
  import) HF_HUB_OFFLINE=0 exec "$python_bin" -m lab.importing "$@" ;;
  grade) exec "$python_bin" -m lab.grading "$@" ;;
  formats) exec "$python_bin" -m lab.resources "$@" ;;
  pipeline) exec "$python_bin" -m lab.operations "$@" ;;
  status) exec "$python_bin" -m lab.launch status ;;
  check)
    uv lock --check
    "$python_bin" -m lab.launch status
    "$python_bin" -m lab.data check
    for folder in experiments/exp-*/; do
      key=$(basename "$folder"); "$python_bin" -m lab.quality "$(echo "${key:0:7}" | tr a-z A-Z)"
    done
    "$python_bin" -m ruff check lab tests
    "$python_bin" -m pytest -q
    npm --prefix web test
    npm --prefix web run build ;;
esac
