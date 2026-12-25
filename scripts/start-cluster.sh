#!/usr/bin/env bash
# Starts Minikube and lets Jenkins use it. Run it once at the beginning and again
# every time the EC2 server has been stopped and started.
set -euo pipefail
docker info > /dev/null 2>&1 || { echo "Docker permission missing. Close this terminal tab, connect again and retry."; exit 1; }

# 30080 = our app, 30030 = Grafana, 30090 = Prometheus
minikube start --driver=docker --cpus=2 --memory=4096 --embed-certs \
  --ports=30080:30080 --ports=30030:30030 --ports=30090:30090
minikube addons enable metrics-server   # gives the HPA its CPU numbers

echo "Giving Jenkins access to the cluster..."
sudo install -d -o jenkins -g jenkins -m 700 /var/lib/jenkins/.kube
kubectl config view --raw --flatten --minify | sudo tee /var/lib/jenkins/.kube/config > /dev/null
sudo chown jenkins:jenkins /var/lib/jenkins/.kube/config
sudo chmod 600 /var/lib/jenkins/.kube/config

echo; echo "Cluster as Jenkins sees it:"
sudo -u jenkins -H kubectl get nodes
echo; echo "Open ports:"; docker port minikube | grep -E '^30' | grep -v '\[::\]'
echo "DONE."
