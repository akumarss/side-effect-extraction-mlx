#!/usr/bin/env bash
# Usage: ./run.sh [setup|data|check|before|train|after|curve|report|analyze|all]
# MODEL=4b ./run.sh all    use the 4B model
# QUICK=1 ./run.sh all     short trial run, kept separate from the real one
set -euo pipefail
cd "$(dirname "$0")"
MODEL="${MODEL:-2b}"; CFG="config/lora_${MODEL}.yaml"; LIMIT=()
PY=.venv/bin/python
if [[ -n "${QUICK:-}" ]]; then
  sed -e 's/^iters: .*/iters: 200/' -e 's/^save_every: .*/save_every: 100/' -e 's/^steps_per_eval: .*/steps_per_eval: 100/' \
      -e 's/^val_batches: .*/val_batches: 10/' -e "s#^adapter_path: .*#adapter_path: adapters/${MODEL}-quick#" "$CFG" > "config/.quick_${MODEL}.yaml"
  CFG="config/.quick_${MODEL}.yaml"; LIMIT=(--limit 10)
fi
ADAPTERS="$(awk '/^adapter_path:/{print $2}' "$CFG")"
step() {
  echo "== $1"
  case "$1" in
    setup)  python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' || { echo "Python 3.10 or newer is needed. Try: brew install python@3.12"; exit 1; }
            [[ -x $PY ]] || python3 -m venv .venv; $PY -m pip install -q -U pip; $PY -m pip install -q -r requirements.txt ;;
    data)   $PY src/prepare_data.py ;;
    check)  $PY src/check_setup.py --config "$CFG" ;;
    before) $PY src/evaluate.py --config "$CFG" --tag before ${LIMIT[@]+"${LIMIT[@]}"} ;;
    train)  # keep earlier checkpoints in a dated folder, so two runs never mix and nothing is deleted
            if [[ -d "$ADAPTERS" ]]; then mv "$ADAPTERS" "${ADAPTERS}-old-$(date +%Y%m%d-%H%M%S)"; fi
            $PY src/train.py --config "$CFG" ;;
    after)  $PY src/evaluate.py --config "$CFG" --tag after --tuned ${LIMIT[@]+"${LIMIT[@]}"} ;;
    curve)  $PY src/evaluate.py --config "$CFG" --curve ${LIMIT[@]+"${LIMIT[@]}"} ;;
    report) $PY src/report.py --config "$CFG" ;;
    analyze) $PY src/analyze.py --config "$CFG" ;;
    *) echo "Unknown step: $1"; exit 1 ;;
  esac
}
if [[ "${1:-all}" == all ]]; then for s in setup data check before train after curve report analyze; do step "$s"; done; else step "$1"; fi
