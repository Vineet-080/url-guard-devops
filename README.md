# URL Guard — End-to-End DevOps & Automation Capstone (ENSP461)

A cloud-native, DevOps-automated rebuild of the **URL Guard** malicious URL detection suite (FastAPI + ML/Heuristic Engine + Chrome Manifest V3 Extension), implementing all 11 DevOps phases: Git/GitHub, Jenkins CI/CD, Docker & Compose, Kubernetes (Scaling, Rolling Update, Rollback, HPA, Ingress, RBAC), Ansible, Terraform, Prometheus & Grafana, Fluentd Logging, DevSecOps (SonarQube, Trivy, Secrets), Blue-Green Deployment, and ArgoCD GitOps.

---

## Project Structure

```text
url-guard-devops/
├── README.md
├── .gitignore
├── Jenkinsfile
├── docker-compose.yml
├── sonar-project.properties
├── backend/
│   ├── app.py                     # FastAPI (/ , /predict, /health, /metrics, /auth/*, /rules/*, /history)
│   ├── auth.py                    # PBKDF2 password hashing & HMAC-SHA256 bearer tokens
│   ├── database.py                # SQLite persistence for users, URL rules CRUD, & scan history
│   ├── dashboard.py               # Responsive web dashboard served at /
│   ├── url_feature_extractor.py   # 22-feature lexical & structural URL extractor
│   ├── heuristic_detector.py      # Weighted rule-based fallback detector
│   ├── train_demo_model.py        # Optional baseline model.joblib generator
│   ├── test_backend.py            # Automated pytest suite
│   ├── requirements.txt
│   ├── Dockerfile                 # Multi-stage, non-root hardened container image
│   ├── run.sh / run.bat
├── extension/                     # Chrome Manifest V3 Extension (auto-retry offline tabs)
├── k8s/                           # Namespace, ConfigMap, Secret, PV/PVC, Deployment, Service, RBAC, HPA, Ingress
│   └── strategies/                # Blue-Green Deployment & Service manifests
├── ansible/                       # Inventory & playbooks (Docker, Kubernetes, App Deploy)
├── terraform/                     # Root config + modules/k8s_app/ (variables, outputs, modules)
├── monitoring/                    # Prometheus scrape config + Grafana datasource & dashboard JSON
├── logging/fluentd/fluent.conf    # Centralized application, container, & Kubernetes log collector
└── gitops/argocd-application.yaml # ArgoCD automated GitOps sync manifest
```

---

## 1. Local Development & Chrome Extension Setup

### Start the Backend Locally
```bash
cd backend && ./run.sh          # Linux/macOS
# or on Windows:
cd backend && run.bat
```
- Open **Web Dashboard**: `http://127.0.0.1:8000/` (Register/Login, scan URLs, manage Allow/Block rules, view scan history).
- Check **Health**: `http://127.0.0.1:8000/health`
- Check **Prometheus Metrics**: `http://127.0.0.1:8000/metrics`
- (Optional) Drop your Colab-exported `model.joblib` into `backend/model.joblib` before starting.

### Load & Connect the Chrome Extension
1. Open `chrome://extensions` in Google Chrome and enable **Developer mode**.
2. Click **Load unpacked** and select `url-guard-devops/extension/`.
3. The extension connects automatically to `http://127.0.0.1:8000/predict` (or Kubernetes NodePort if port-forwarded to `8000`).

---

## 2. Phase 1: Version Control (Git & GitHub)
```bash
git init
git checkout -b main
git add .
git commit -m "Initial URL Guard DevOps capstone commit"

# Feature branching & merge workflow
git checkout -b feature/auth-dashboard
# ... make edits ...
git add . && git commit -m "Add auth and rules CRUD"
git checkout main
git merge feature/auth-dashboard

# Connect & push to GitHub
git remote add origin https://github.com/<your-username>/url-guard-devops.git
git push -u origin main
```

---

## 3. Phase 3: Docker & Full Observability Stack (Docker Compose)
Run the FastAPI API, Prometheus, Grafana, and Fluentd together:
```bash
docker compose up -d --build
docker compose ps
```
- **API & Web UI:** `http://localhost:8000`
- **Prometheus:** `http://localhost:9090` (Targets → `url-guard-api:8000/metrics`)
- **Grafana:** `http://localhost:3000` (Login: `admin` / `admin`; import `monitoring/grafana-dashboard.json`)
- **Fluentd Logs:** `docker compose logs -f fluentd`

---

## 4. Phase 2 & 9: Jenkins CI/CD & DevSecOps
1. In Jenkins, install plugins: **Git**, **Pipeline**, **Docker Pipeline**, **JUnit**, and **SonarQube Scanner**.
2. Add Credentials in **Manage Jenkins → Credentials**:
   - `dockerhub-creds` (Username/Password for Docker Hub)
   - `sonarqube-token` (Secret text for SonarQube)
   - `kubeconfig-file` (Secret file for `~/.kube/config`)
3. Create a **Pipeline** job pointing to your GitHub repo (`Jenkinsfile`), enable **GitHub hook trigger for GITScm polling**, and configure a GitHub Webhook (`http://<jenkins-host>:8080/github-webhook/`).
4. Manual SonarQube check:
   ```bash
   sonar-scanner -Dsonar.login=<YOUR_SONAR_TOKEN>
   ```

---

## 5. Phase 4 & 10: Kubernetes & Blue-Green Deployment
Update the image name in `k8s/deployment.yaml` and `Jenkinsfile` (`your-dockerhub-user/url-guard-api`), then deploy:
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/rbac.yaml -f k8s/configmap.yaml -f k8s/secret.yaml -f k8s/pvc.yaml
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml -f k8s/ingress.yaml
kubectl get all -n url-guard
```
### Scaling, Rolling Update & Rollback
```bash
# Scale replicas
kubectl scale deployment/url-guard-api --replicas=4 -n url-guard

# Rolling update
kubectl set image deployment/url-guard-api url-guard-api=your-dockerhub-user/url-guard-api:2.0.0 -n url-guard
kubectl rollout status deployment/url-guard-api -n url-guard

# Rollback
kubectl rollout undo deployment/url-guard-api -n url-guard
```
### Blue-Green Traffic Switch
```bash
kubectl apply -f k8s/strategies/ -n url-guard
# Switch live traffic from blue -> green
kubectl patch service url-guard-blue-green-svc -n url-guard -p '{"spec":{"selector":{"version":"green"}}}'
```

---

## 6. Phase 5: Ansible Automation
```bash
ansible-playbook -i ansible/inventory.ini ansible/playbooks/setup_docker.yml
ansible-playbook -i ansible/inventory.ini ansible/playbooks/setup_k8s.yml
ansible-playbook -i ansible/inventory.ini ansible/playbooks/deploy_app.yml
```

---

## 7. Phase 6: Terraform Infrastructure Provisioning
```bash
cd terraform
terraform init
terraform plan -var="container_image=your-dockerhub-user/url-guard-api:latest"
terraform apply -auto-approve -var="container_image=your-dockerhub-user/url-guard-api:latest"
terraform output
```

---

## 8. Phase 11: GitOps with ArgoCD
Update `repoURL` in `gitops/argocd-application.yaml`, then apply:
```bash
kubectl create namespace argocd
kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
kubectl apply -f gitops/argocd-application.yaml
```
