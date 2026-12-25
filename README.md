# Exam Clash Solver

Makes an exam timetable in which no student group has two papers at the same time.
Three Python (Flask) services and a PostgreSQL database, deployed with Jenkins, Docker and Kubernetes,
and monitored with Prometheus and Grafana.

| Service | Port | Job |
|---|---|---|
| web | 5000 | Pages for the user. Calls the other two services over HTTP |
| courses | 5001 | Stores courses and their student groups |
| scheduler | 5002 | Gets courses from `courses`, tries many timetables, saves the best. Scaled by the HPA |
| postgres | 5432 | Stores courses and timetables on a persistent volume |

## Folders

| Path | Contents |
|---|---|
| `Jenkinsfile` | The eight-stage CI/CD pipeline |
| `services/` | Code, unit tests and Dockerfile of each service |
| `functional-tests/`, `docker-compose.test.yml` | Selenium tests and the temporary environment they run in |
| `k8s/` | Deployments, Services, PV, PVC and HPA |
| `monitoring/` | Prometheus, kube-state-metrics, Grafana and the dashboard |
| `loadtest/` | Locust load tests |
| `scripts/` | Server setup, fault test, update test and cleanup |

`IMAGE_PREFIX` and `IMAGE_TAG` in `k8s/` are filled in by Jenkins with the DockerHub username and build number.

After deployment: application on port 30080, Grafana on 30030, Prometheus on 30090.
Course project for CSC336.
