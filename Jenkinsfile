// CI/CD pipeline for the Exam Clash Solver.
// If any stage fails, Jenkins skips every stage after it.
pipeline {
    agent any

    triggers {
        githubPush()   // run when GitHub sends a webhook
    }

    options {
        disableConcurrentBuilds()
        timestamps()
        skipDefaultCheckout()
        timeout(time: 2, unit: 'HOURS')
        buildDiscarder(logRotator(numToKeepStr: '15'))
    }

    parameters {
        booleanParam(name: 'RUN_CLEANUP', defaultValue: false,
            description: 'Remove everything at the end of this build (after the delay below)')
        string(name: 'CLEANUP_DELAY_MINUTES', defaultValue: '10',
            description: 'How long to wait before the cleanup starts')
        choice(name: 'DEMO_FAILURE', choices: ['none', 'build', 'unit-test', 'functional-test'],
            description: 'Break one stage on purpose to show that later stages are skipped')
    }

    environment {
        // Jenkins also creates DOCKERHUB_USR and DOCKERHUB_PSW from this credential
        DOCKERHUB = credentials('dockerhub-creds')
        IMAGE_TAG = "${BUILD_NUMBER}"
        SERVICES  = 'web courses scheduler'
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                checkout scm
                sh '''
                    echo "Repository : $(git config --get remote.origin.url)"
                    echo "Branch     : ${GIT_BRANCH:-$(git name-rev --name-only HEAD)}"
                    echo "Commit     : $(git log -1 --format='%h by %an: %s')"
                    echo "Checkout   : SUCCESS"
                    git status --short --branch
                    rm -rf reports rendered
                    mkdir -p reports/unit reports/functional
                '''
            }
        }

        stage('2. Code Build') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    args '-e HOME=/tmp'
                    reuseNode true   // use the same workspace as the other stages
                }
            }
            steps {
                sh '''
                    set -e
                    if [ "$DEMO_FAILURE" = "build" ]; then
                        echo "Deliberate build failure for the demonstration"
                        exit 1
                    fi
                    for s in $SERVICES; do
                        echo "=== Building $s ==="
                        python -m venv --clear services/$s/.venv
                        services/$s/.venv/bin/pip install --quiet --no-cache-dir --disable-pip-version-check -r services/$s/requirements-dev.txt
                        services/$s/.venv/bin/python -m compileall -q services/$s/*.py
                        services/$s/.venv/bin/pip check
                    done
                '''
            }
        }

        stage('3. Unit Testing') {
            agent {
                docker {
                    image 'python:3.12-slim'
                    args '-e HOME=/tmp'
                    reuseNode true
                }
            }
            steps {
                sh '''
                    set -e
                    if [ "$DEMO_FAILURE" = "unit-test" ]; then export DEMO_FAIL=1; fi
                    for s in $SERVICES; do
                        echo "=== Testing $s ==="
                        (cd services/$s && .venv/bin/python -m pytest -v -o junit_suite_name=$s --junitxml=$WORKSPACE/reports/unit/$s.xml)
                    done
                '''
            }
            post {
                always {
                    junit testResults: 'reports/unit/*.xml', allowEmptyResults: true
                }
            }
        }

        stage('4. Docker Image Creation') {
            steps {
                script {
                    sh 'echo "$DOCKERHUB_PSW" | docker login -u "$DOCKERHUB_USR" --password-stdin'
                    for (service in env.SERVICES.split(' ')) {
                        // docker.build comes from the Docker Pipeline plugin
                        def image = docker.build("${DOCKERHUB_USR}/exam-${service}:${IMAGE_TAG}",
                            "--build-arg APP_VERSION=${IMAGE_TAG} services/${service}")
                        image.push()
                        image.push('latest')
                    }
                    sh 'docker images --filter "reference=$DOCKERHUB_USR/exam-*"'
                }
            }
        }

        stage('5. Functional Testing') {
            environment {
                IMAGE_PREFIX = "${DOCKERHUB_USR}"
                DEMO_FAIL = "${params.DEMO_FAILURE == 'functional-test' ? '1' : '0'}"
            }
            steps {
                sh '''
                    set -e
                    docker compose -f docker-compose.test.yml build tests
                    docker compose -f docker-compose.test.yml up -d --wait web chrome
                    docker compose -f docker-compose.test.yml run --rm -T --user "$(id -u):$(id -g)" tests
                '''
            }
            post {
                failure {
                    sh 'docker compose -f docker-compose.test.yml logs --tail=60 web courses scheduler || true'
                }
                always {
                    junit testResults: 'reports/functional/*.xml', allowEmptyResults: true
                    archiveArtifacts artifacts: 'reports/functional/**', allowEmptyArchive: true
                    sh 'docker compose -f docker-compose.test.yml --profile tests down -v --remove-orphans || true'
                }
            }
        }

        stage('6. Kubernetes Deployment') {
            steps {
                sh '''
                    set -e
                    # Put this build's image names into the Kubernetes files
                    mkdir -p rendered
                    for f in k8s/*.yaml; do
                        sed -e "s|IMAGE_PREFIX|$DOCKERHUB_USR|g" -e "s|IMAGE_TAG|$IMAGE_TAG|g" "$f" > "rendered/$(basename "$f")"
                    done
                    kubectl apply -f rendered/00-namespace.yaml
                    kubectl apply -f rendered/
                    for d in postgres courses scheduler web; do
                        kubectl -n exam-app rollout status deployment/$d --timeout=300s
                    done
                    kubectl -n exam-app get deployments,pods,services,hpa,pvc -o wide

                    # Check that the new version really answers
                    NODE_IP=$(kubectl get nodes -o jsonpath='{.items[0].status.addresses[?(@.type=="InternalIP")].address}')
                    curl --fail --silent --show-error --retry 10 --retry-delay 3 --retry-all-errors "http://$NODE_IP:30080/" > /dev/null
                    curl --fail --silent "http://$NODE_IP:30080/version"
                    echo
                '''
            }
        }

        stage('7. Prometheus and Grafana') {
            steps {
                sh '''
                    set -e
                    kubectl apply -f monitoring/00-namespace.yaml
                    kubectl -n monitoring create configmap grafana-dashboards \
                        --from-file=exam-clash-solver.json=monitoring/dashboard.json \
                        --dry-run=client -o yaml | kubectl apply -f -
                    kubectl apply -f monitoring/10-kube-state-metrics.yaml -f monitoring/20-prometheus.yaml -f monitoring/30-grafana.yaml
                    for d in kube-state-metrics prometheus grafana; do
                        kubectl -n monitoring rollout status deployment/$d --timeout=420s
                    done
                    kubectl -n monitoring get pods,services
                '''
            }
        }

        stage('8. Cleanup') {
            when { expression { return params.RUN_CLEANUP } }
            steps {
                echo "Cleanup starts in ${params.CLEANUP_DELAY_MINUTES} minutes. Check the application and Grafana now."
                sleep time: params.CLEANUP_DELAY_MINUTES.toInteger(), unit: 'MINUTES'
                sh 'bash scripts/cleanup.sh "$DOCKERHUB_USR"'
            }
        }
    }

    post {
        success { echo "Build ${BUILD_NUMBER} finished successfully." }
        failure { echo "Build ${BUILD_NUMBER} failed. The stages after the failed one were skipped." }
        always  { sh 'docker logout || true' }
    }
}
