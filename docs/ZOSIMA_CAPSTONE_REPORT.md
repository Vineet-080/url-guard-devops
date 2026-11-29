# Design and Implementation of an End-to-End DevOps Pipeline for URL Guard (ENSP461 Capstone Report)

**Course:** DevOps & Automation Lab (ENSP461) — B.Tech CSE (Semester VII)  
**GitHub Repository URL:** `https://github.com/<your-username>/url-guard-devops`  
**Submitted By:** `[Student Name(s) & Roll Number(s)]`

---

## 1. Problem Statement
Manual software deployment is slow, error-prone, and difficult to scale. In security-critical applications such as malicious URL detection, teams must deliver model updates, API changes, and browser integrations rapidly and reliably while maintaining strict observability, secret hygiene, and zero-downtime rollouts. This capstone automates the complete software delivery lifecycle for **URL Guard** using industry-standard open-source DevOps tools.

## 2. Objectives
- Automate source control, branching, and conflict resolution using Git and GitHub.
- Implement CI/CD pipelines in Jenkins triggered automatically on `git push`.
- Containerize the FastAPI + ML/Heuristic application using a hardened non-root `Dockerfile` and `docker-compose.yml`.
- Orchestrate workloads on Kubernetes using Deployments, Services, ConfigMaps, Secrets, PersistentVolumes, RBAC, HPA, and Ingress.
- Automate host setup and cloud-native provisioning using Ansible and Terraform modules.
- Configure Prometheus/Grafana monitoring, Fluentd centralized logging, SonarQube/Trivy security checks, Blue-Green deployment, and ArgoCD GitOps.

## 3. System Architecture
```text
Developer (Git Push) → GitHub → Jenkins CI (Pytest + SonarQube + Docker Build + Trivy Scan)
    → Docker Hub → Kubernetes Cluster (Deployment / Blue-Green / HPA / Ingress / ArgoCD GitOps)
    → Prometheus & Grafana (Metrics) + Fluentd (Centralized Logs) → End User (Web Dashboard & Chrome Extension)
```

## 4. Tools & Technologies Used
| Phase | Tool / Technology | Purpose |
| :--- | :--- | :--- |
| Application | Python 3.11, FastAPI, SQLite, Chrome MV3 | Auth, URL Rules CRUD, Scan History, `/predict`, `/metrics`, Extension |
| Version Control | Git, GitHub | Branching, merging, conflict resolution, webhooks |
| CI/CD | Jenkins (`Jenkinsfile`) | Automated build, `pytest` + JUnit, Docker push, K8s rollout |
| Containerization | Docker, Docker Compose | Multi-stage non-root image & 4-service observability stack |
| Orchestration | Kubernetes (`k8s/`), Helm (`helm/`) | Scaling, rolling updates, rollback, RBAC, HPA, Ingress |
| Automation & IaC | Ansible, Terraform (`modules/k8s_app`) | Playbooks for Docker/K8s/Deploy; modular Terraform IaC |
| Monitoring & Logging | Prometheus, Grafana, Fluentd | CPU, memory, prediction rate/latency, centralized JSON logs |
| Security & GitOps | SonarQube, Trivy, K8s Secrets, ArgoCD | Static analysis, container CVE scan, Blue-Green, GitOps sync |

## 5. Implementation Evidence & Screenshots
*(Follow `docs/EVIDENCE_WALKTHROUGH.md` to capture and insert your 12 screenshots below before exporting to PDF for ZOSIMA.)*

- **Application & Extension:** `[Insert Screenshot 1: Web Dashboard]`, `[Insert Screenshot 2: Chrome Extension Popup]`, `[Insert Screenshot 3: Pytest Results]`
- **Git & GitHub:** `[Insert Screenshot 4: Git Graph & GitHub Repo]`
- **Docker & Observability:** `[Insert Screenshot 5: Docker Compose PS]`, `[Insert Screenshot 6: Grafana Dashboard]`, `[Insert Screenshot 7: Fluentd Logs]`
- **Jenkins & Security:** `[Insert Screenshot 8: Jenkins Pipeline Stage View]`, `[Insert Screenshot 9: SonarQube Quality Gate]`
- **Kubernetes, Ansible, Terraform, GitOps:** `[Insert Screenshot 10: Kubectl Get All & Rollout]`, `[Insert Screenshot 11: Ansible & Terraform Output]`, `[Insert Screenshot 12: Blue-Green & ArgoCD]`

## 6. Challenges & Solutions
- **Training-Serving Parity:** Solved by sharing the exact 22-feature `url_feature_extractor.py` between Colab training and FastAPI inference, plus a heuristic fallback when `model.joblib` is absent.
- **Extension Offline Caching:** Resolved stale `"offline"` tab states in `background.js` by automatically retrying `"offline"` tabs when activated or when the popup opens.

## 7. Future Scope & Conclusions
This capstone demonstrates an end-to-end, reproducible DevOps pipeline for a real-world cybersecurity application. Future enhancements include PostgreSQL RDS integration in Terraform, Slack/Email webhook alerts on Prometheus Alertmanager thresholds, and Canary traffic splitting via Istio or NGINX Ingress.
