#!/usr/bin/env bash
# Shared by the load test scripts
cd "$(dirname "$0")/.." || exit 1
NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
APP="http://$NODE_IP:30080"
mkdir -p results
curl --fail --silent --show-error -X POST "$APP/api/sample" > /dev/null || { echo "The application is not answering at $APP"; exit 1; }

locust() {  # locust <file> <name> [extra options]
  local file=$1 name=$2; shift 2
  docker run --rm --network host --user "$(id -u):$(id -g)" -e HOME=/tmp \
    -v "$PWD/loadtest:/mnt/locust:ro" -v "$PWD/results:/results" -w /mnt/locust \
    locustio/locust:latest -f "/mnt/locust/$file" --headless --host "$APP" \
    --csv "/results/$name" --only-summary --exit-code-on-error 0 "$@"
}
pods() { kubectl -n exam-app get deployment scheduler -o jsonpath='{.status.readyReplicas}'; }
