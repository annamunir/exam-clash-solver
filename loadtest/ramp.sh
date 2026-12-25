#!/usr/bin/env bash
# Gradually raises the load and records how the HPA changes the number of pods (about 9 minutes).
set -euo pipefail
source "$(dirname "$0")/common.sh"
LOG=results/hpa-log.txt
: > "$LOG"

watch_hpa() {
  while true; do
    printf '%s  %s\n' "$(date +%T)" "$(kubectl -n exam-app get hpa scheduler --no-headers)" | tee -a "$LOG"
    sleep 15
  done
}
echo "TIME      NAME  REFERENCE  CPU NOW/TARGET  MIN  MAX  REPLICAS  AGE"
watch_hpa &
WATCHER=$!
trap 'kill $WATCHER 2>/dev/null || true' EXIT

locust locustfile_ramp.py ramp
echo "Load finished. Watching the pods scale back down for 3 minutes..."
sleep 180
echo "Saved to $LOG"
