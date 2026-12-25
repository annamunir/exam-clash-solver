#!/usr/bin/env bash
# Measures performance before and after scaling (about 11 minutes).
set -euo pipefail
source "$(dirname "$0")/common.sh"
HPA=k8s/50-scheduler-hpa.yaml
trap 'kubectl apply -f $HPA > /dev/null' EXIT   # always switch autoscaling back on

echo "== Turning autoscaling off and using 1 scheduler pod"
kubectl -n exam-app delete hpa scheduler --ignore-not-found
kubectl -n exam-app scale deployment scheduler --replicas=1
kubectl -n exam-app rollout status deployment scheduler --timeout=120s
sleep 20

echo "== Test 1 of 3: normal load, 1 pod"
locust locustfile.py normal -u 2 -r 2 -t 90s
P1=$(pods); sleep 15
echo "== Test 2 of 3: heavy load, still 1 pod"
locust locustfile.py heavy_1pod -u 15 -r 5 -t 150s
P2=$(pods)

echo "== Turning autoscaling on and warming up for 3 minutes"
kubectl apply -f "$HPA"
locust locustfile.py warmup -u 15 -r 5 -t 180s > /dev/null
echo "== Test 3 of 3: the same heavy load after scaling"
locust locustfile.py heavy_scaled -u 15 -r 5 -t 150s
P3=$(pods)

python3 loadtest/summary.py "normal:Normal load:2:$P1" "heavy_1pod:Heavy load, before scaling:15:$P2" "heavy_scaled:Heavy load, after scaling:15:$P3" | tee results/comparison.txt
