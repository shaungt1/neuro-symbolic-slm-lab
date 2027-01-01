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
    uv sync --locked --extra ml --extra export --extra assistant --extra cloud --system-certs
    npm --prefix web ci
    mkdir -p models runs experiments
    echo "Dependencies installed. Use ./start.sh all when ready."
    exit ;;
  5|check) action=check ;;
  6) read -rp "e4b, 12b, e2b, all, or a Hugging Face name such as Qwen/Qwen3-0.6B: " model; set -- download "$model"; action=download ;;
  7|status) action=status ;;
  8) read -rp "Experiment, for example EXP-001: " key; set -- quality "$key"; action=quality ;;
  search) action=search ;;
  audit) action=audit ;;
  parts) action=parts ;;
  data|quality|benchmark|pipeline|download|formats|experiment|folders|library|catalogue|verdict|judge|grade|explore|import|manual|originals|passport|compress|cloud) action=$1 ;;
  0|exit) exit ;;
  *) echo "Usage: ./start.sh [all|api|ui|setup|check|audit|parts|status|download MODEL|search WORDS|experiment ...|quality EXP-001|benchmark ...|pipeline ...|formats ...|folders ...|originals ...|passport card MODEL|compress list|cloud check|library ...|catalogue find WORDS|verdict TEST TEST|judge ...|grade ...|explore EXP-001|import look OWNER/NAME|import add EXP-001 SET|data ...]" >&2; exit 2 ;;
esac
shift
python_bin=.venv/Scripts/python.exe
[[ -f "$python_bin" ]] || python_bin=.venv/bin/python
if [[ ! -f "$python_bin" && "$action" != audit && "$action" != parts ]]; then echo "Run ./start.sh setup first." >&2; exit 1; fi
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
  compress) [[ $# -gt 0 ]] || set -- list; exec "$python_bin" -m lab.formats "$@" ;;
  cloud) [[ $# -gt 0 ]] || set -- check; exec "$python_bin" -m lab.cloud "$@" ;;
  passport) exec "$python_bin" -m lab.passport "$@" ;;
  library) [[ $# -gt 0 ]] || set -- list; exec "$python_bin" -m lab.library "$@" ;;
  catalogue) [[ $# -gt 0 ]] || set -- counts; exec "$python_bin" -m lab.catalogue "$@" ;;
  verdict) exec "$python_bin" -m lab.verdicts "$@" ;;
  judge) exec "$python_bin" -m lab.judges "$@" ;;
  explore) exec "$python_bin" -m lab.explore "$@" ;;
  import) HF_HUB_OFFLINE=0 exec "$python_bin" -m lab.importing "$@" ;;
  grade) exec "$python_bin" -m lab.grading "$@" ;;
  formats) exec "$python_bin" -m lab.resources "$@" ;;
  manual) exec "$python_bin" -m lab.manual "$@" ;;
  pipeline) exec "$python_bin" -m lab.operations "$@" ;;
  status) exec "$python_bin" -m lab.launch status ;;
  audit)
    # Asks public databases about known security problems. Sends the names and versions of packages, nothing else.
    # Looked at on 2026-12-29 and left out, because the lab never calls these parts:
    #   GHSA-rr9w-vmjp-9cg9  Pillow ImageMath. No fixed version yet
    #   PYSEC-2026-139       PyTorch, loading .pt2 files. No fixed version yet
    #   PYSEC-2025-194       PyTorch torch.jit.script. Fixed in 2.13, so it goes with the next PyTorch update
    mkdir -p runs
    uv export --no-dev --all-extras --no-hashes --format requirements-txt -q | grep -Ev '^(#|-e)' | sed 's/+cu128//' > runs/packages.txt
    uvx pip-audit -r runs/packages.txt --no-deps --disable-pip --ignore-vuln GHSA-rr9w-vmjp-9cg9 \
      --ignore-vuln PYSEC-2026-139 --ignore-vuln PYSEC-2025-194
    npm --prefix web audit ;;
  parts)
    # The lab's own parts lists (CycloneDX), for programs that check where software comes from.
    mkdir -p runs
    uv export --no-dev --all-extras --format cyclonedx1.5 -q -o runs/parts-python.cdx.json
    npm --prefix web sbom --omit dev --sbom-format cyclonedx > runs/parts-web.cdx.json
    echo "Written: runs/parts-python.cdx.json and runs/parts-web.cdx.json" ;;
  check)
    uv lock --check
    "$python_bin" -m lab.launch status
    "$python_bin" -m lab.data check
    "$python_bin" -m lab.manual --check
    for folder in experiments/exp-*/; do
      key=$(basename "$folder"); "$python_bin" -m lab.quality "$(echo "${key:0:7}" | tr a-z A-Z)"
    done
    "$python_bin" -m ruff check lab tests conftest.py experiments
    "$python_bin" -m pytest -q
    npm --prefix web test
    npm --prefix web run build ;;
esac
