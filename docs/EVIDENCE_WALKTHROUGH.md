# End-to-End Evidence & Screenshot Walkthrough (ENSP461 Capstone)

Follow these steps in order from beginning to end. Capture a screenshot at each **[SCREENSHOT]** marker to paste into your ZOSIMA Capstone Document (`docs/ZOSIMA_CAPSTONE_REPORT.md`).

---

## Step 1 — Local Application & Chrome Extension (15 Marks)
1. Start the backend:
   ```bash
   cd backend && ./run.sh
   ```
2. Open `http://127.0.0.1:8000/` in Chrome, register a user, log in, add a custom rule (e.g. `test-phish.tk`), and scan a URL.
   - **[SCREENSHOT 1]:** Web Dashboard showing logged-in user, custom rule added, and scan result.
3. Load `extension/` unpacked in `chrome://extensions` (Developer mode) and click the URL Guard icon.
   - **[SCREENSHOT 2]:** Chrome Extension popup showing `SAFE` or `MALICIOUS` verdict and Safety Tips.
4. Run unit tests:
   ```bash
   cd backend && source .venv/bin/activate && pytest test_backend.py -v
   ```
   - **[SCREENSHOT 3]:** Terminal showing all unit tests passing.

---

## Step 2 — Git & GitHub Version Control (10 Marks)
1. Initialize Git and push initial commit:
   ```bash
   git init
   git checkout -b main
   git add .
   git commit -m "chore: initial URL Guard DevOps capstone structure"
   git remote add origin https://github.com/<your-username>/url-guard-devops.git
   git push -u origin main
   ```
2. Demonstrate branching, merge conflict resolution, and commit history:
   ```bash
   git checkout -b feature/custom-rules
   echo "# Branch A update" >> sample_logs/url_guard_app.log
   git commit -am "feat: update sample log on feature branch"

   git checkout main
   echo "# Main branch update" >> sample_logs/url_guard_app.log
   git commit -am "docs: update sample log on main"

   git merge feature/custom-rules || true
   # Open sample_logs/url_guard_app.log, remove <<<<<<< / ======= / >>>>>>> markers, save
   git add sample_logs/url_guard_app.log
   git commit -m "fix: resolve merge conflict in sample_logs"
   git push origin main
   git log --oneline --graph --all -n 10
   ```
   - **[SCREENSHOT 4]:** `git log --oneline --graph --all` terminal output + GitHub repository page showing commits and branches.

---

## Step 3 — Docker & Docker Compose Stack (10 Marks)
```bash
docker compose up -d --build
docker compose ps
curl http://127.0.0.1:8000/health
```
- **[SCREENSHOT 5]:** `docker compose ps` showing `url-guard-api`, `url-guard-prometheus`, `url-guard-grafana`, and `url-guard-fluentd` running (`Up`).

---

## Step 4 — Monitoring (Prometheus & Grafana) & Logging (Fluentd) (5 Marks)
1. Open Prometheus (`http://127.0.0.1:9090/targets`) and verify `url-guard-api` target is `UP`.
2. Generate traffic (`curl -X POST http://127.0.0.1:8000/predict -H "Content-Type: application/json" -d '{"url":"http://192.168.1.10/login"}'`).
3. Open Grafana (`http://127.0.0.1:3000`, login `admin`/`admin`), import `monitoring/grafana-dashboard.json`.
   - **[SCREENSHOT 6]:** Grafana dashboard showing CPU, Memory, Prediction Rate, and Latency.
4. Check Fluentd logs:
   ```bash
   docker compose logs --tail=30 fluentd
   ```
   - **[SCREENSHOT 7]:** Terminal showing centralized JSON logs collected by Fluentd.

---

## Step 5 — Jenkins CI/CD & SonarQube Security (15 Marks)
1. Configure Jenkins credentials (`dockerhub-creds`, `sonarqube-token`, `kubeconfig-file`) and create a Pipeline job using `Jenkinsfile`.
2. Trigger a build via `git push origin main`.
   - **[SCREENSHOT 8]:** Jenkins Stage View showing green stages (Checkout → Build → Test → SonarQube → Docker Build → Trivy Scan → Push → Deploy).
   - **[SCREENSHOT 9]:** SonarQube dashboard showing `url-guard-devops` Quality Gate Passed.

---

## Step 6 — Kubernetes Deployment, Scaling, Rollout & Rollback (15 Marks)
```bash
kubectl apply -f k8s/namespace.yaml
kubectl apply -f k8s/rbac.yaml -f k8s/configmap.yaml -f k8s/secret.yaml -f k8s/pvc.yaml
kubectl apply -f k8s/deployment.yaml -f k8s/service.yaml -f k8s/hpa.yaml -f k8s/ingress.yaml
kubectl get all -n url-guard

# Scaling
kubectl scale deployment/url-guard-api --replicas=4 -n url-guard
kubectl get pods -n url-guard

# Rolling Update & Rollback
kubectl set image deployment/url-guard-api url-guard-api=your-dockerhub-user/url-guard-api:2.0.0 -n url-guard
kubectl rollout status deployment/url-guard-api -n url-guard
kubectl rollout undo deployment/url-guard-api -n url-guard
```
- **[SCREENSHOT 10]:** `kubectl get all -n url-guard` showing pods, NodePort service, HPA, and rollout/rollback status.

---

## Step 7 — Ansible & Terraform Automation (20 Marks)
```bash
# Ansible
ansible-playbook -i ansible/inventory.ini ansible/playbooks/deploy_app.yml

# Terraform
cd terraform
terraform init
terraform plan -var="container_image=your-dockerhub-user/url-guard-api:latest"
terraform apply -auto-approve -var="container_image=your-dockerhub-user/url-guard-api:latest"
terraform output
```
- **[SCREENSHOT 11]:** Ansible playbook `PLAY RECAP` (`failed=0`) and Terraform `Apply complete!` output.

---

## Step 8 — Blue-Green Deployment & ArgoCD GitOps (5 Marks)
```bash
# Blue-Green
kubectl apply -f k8s/strategies/ -n url-guard
kubectl patch service url-guard-blue-green-svc -n url-guard -p '{"spec":{"selector":{"version":"green"}}}'

# ArgoCD
kubectl apply -f gitops/argocd-application.yaml
```
- **[SCREENSHOT 12]:** Blue-Green service patch output + ArgoCD UI/CLI showing `Synced` and `Healthy`.
