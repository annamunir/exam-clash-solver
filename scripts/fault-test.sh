#!/usr/bin/env bash
# Deletes one web pod and checks the application stays available while Kubernetes replaces it.
set -euo pipefail
URL="http://$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}'):30080/"
echo "== Before"; kubectl -n exam-app get pods -l app=web
VICTIM=$(kubectl -n exam-app get pods -l app=web -o jsonpath='{.items[0].metadata.name}')
echo; echo "== $(date +%T) Killing $VICTIM"
kubectl -n exam-app delete pod "$VICTIM" --grace-period=0 --force 2>/dev/null
ok=0; bad=0
for i in $(seq 1 30); do
  if curl -sf -m 5 -o /dev/null "$URL"; then ok=$((ok+1)); else bad=$((bad+1)); fi
  if [ $((i % 5)) -eq 1 ]; then echo; date +%T; kubectl -n exam-app get pods -l app=web --no-headers; fi
  sleep 1
done
echo; echo "== After"; kubectl -n exam-app get pods -l app=web
echo; echo "Requests answered: $ok    Requests failed: $bad"
