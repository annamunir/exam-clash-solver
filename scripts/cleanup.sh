#!/usr/bin/env bash
# Removes the application, the monitoring tools and this project's local containers and images.
# Usage: bash scripts/cleanup.sh <dockerhub-username>
set -u
DOCKER_USER="${1:?Give your DockerHub username}"

echo "== Kubernetes resources before cleanup"
kubectl get deployments,services,hpa,pvc -n exam-app
kubectl get deployments,services -n monitoring

echo "== Deleting Deployments, Services, HPA and storage claims"
kubectl delete namespace exam-app monitoring --ignore-not-found --timeout=180s
kubectl delete pv exam-postgres-pv --ignore-not-found --timeout=60s
kubectl delete clusterrole,clusterrolebinding -l app.kubernetes.io/part-of=exam-monitoring --ignore-not-found

echo "== Removing test containers"
export IMAGE_PREFIX="$DOCKER_USER" IMAGE_TAG=none
docker compose -f docker-compose.test.yml --profile tests down -v --remove-orphans

echo "== Removing project images"
IMAGES=$(docker images --format '{{.Repository}}:{{.Tag}}' --filter "reference=$DOCKER_USER/exam-*"; docker images --format '{{.Repository}}:{{.Tag}}' --filter "reference=exam-functional-tests")
if [ -n "$IMAGES" ]; then echo "$IMAGES" | xargs docker rmi -f; fi
docker image prune -f

echo "== After cleanup"
kubectl get namespaces
echo "Project images left:"
docker images --filter "reference=$DOCKER_USER/exam-*"
echo "Cleanup finished."
