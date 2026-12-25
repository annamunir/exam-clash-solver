#!/usr/bin/env bash
# Installs Docker, Java, Jenkins, kubectl and Minikube on Ubuntu 24.04. Safe to run again.
set -euo pipefail
step() { echo; echo "===== $* ====="; }
export DEBIAN_FRONTEND=noninteractive NEEDRESTART_MODE=a
[ "$(uname -m)" = "x86_64" ] || { echo "This needs an x86 (Intel/AMD) server, not ARM."; exit 1; }

step "Docker, Compose, Git and Java 21"
sudo -E apt-get update
sudo -E apt-get install -y docker.io docker-buildx docker-compose-v2 git curl wget fontconfig openjdk-21-jre-headless
sudo systemctl enable --now docker

step "Jenkins"
sudo mkdir -p /etc/apt/keyrings
sudo wget -q -O /etc/apt/keyrings/jenkins-keyring.asc https://pkg.jenkins.io/debian-stable/jenkins.io-2026.key
echo "deb [signed-by=/etc/apt/keyrings/jenkins-keyring.asc] https://pkg.jenkins.io/debian-stable binary/" | sudo tee /etc/apt/sources.list.d/jenkins.list > /dev/null
sudo -E apt-get update
sudo -E apt-get install -y jenkins

step "kubectl and Minikube"
cd /tmp
KUBECTL_VERSION=$(curl -fsSL https://dl.k8s.io/release/stable.txt)
curl -fsSLo kubectl "https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/amd64/kubectl"
sudo install -m 0755 kubectl /usr/local/bin/kubectl
curl -fsSLo minikube https://github.com/kubernetes/minikube/releases/latest/download/minikube-linux-amd64
sudo install -m 0755 minikube /usr/local/bin/minikube
rm -f kubectl minikube

step "Permission for you and Jenkins to use Docker"
sudo usermod -aG docker "$USER"
sudo usermod -aG docker jenkins
sudo systemctl enable jenkins
sudo systemctl restart jenkins

step "Installed versions"
docker --version
docker compose version
java -version 2>&1 | head -1
git --version
kubectl version --client | head -1
minikube version | head -1
echo "Jenkins is $(systemctl is-active jenkins)"
echo
echo "DONE. Now close this terminal tab and connect again."
