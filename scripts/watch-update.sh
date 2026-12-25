#!/usr/bin/env bash
# Calls the application twice a second and shows which version answers. Stop with Ctrl+C.
URL="http://$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}'):30080/version"
ok=0; bad=0; last=""
finish() { echo; echo "Requests answered: $ok    Requests failed: $bad"; exit 0; }
trap finish INT TERM
echo "Watching $URL. Press Ctrl+C to stop."
while true; do
  if reply=$(curl -sf -m 5 "$URL"); then
    ok=$((ok+1)); version=$(echo "$reply" | sed -E 's/.*"version": ?"([^"]*)".*/\1/')
    if [ "$version" != "$last" ]; then echo; echo "$(date +%T)  version $version is answering"; last=$version; else printf '.'; fi
  else bad=$((bad+1)); echo; echo "$(date +%T)  REQUEST FAILED"; fi
  sleep 0.5
done
