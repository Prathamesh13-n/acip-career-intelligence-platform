# Run ACIP on Minikube

Start Minikube with a working container runtime, then build the local image and create the namespace.

```powershell
minikube start --driver docker
minikube image build -t acip:local .
minikube image build -t acip-minio:local -f infrastructure/docker/minio.Dockerfile .
kubectl create namespace acip
```

Set `ACIP_DB_PASSWORD`, `ACIP_DB_ROOT_PASSWORD`, `ACIP_SECRET_KEY`, `ACIP_MINIO_ACCESS_KEY` and `ACIP_MINIO_SECRET_KEY` in your PowerShell environment. Use unique values, a URL-safe database password and a MinIO secret of at least eight characters.

```powershell
kubectl -n acip create secret generic acip-mysql --from-literal=MYSQL_DATABASE=acip --from-literal=MYSQL_USER=acip "--from-literal=MYSQL_PASSWORD=$env:ACIP_DB_PASSWORD" "--from-literal=MYSQL_ROOT_PASSWORD=$env:ACIP_DB_ROOT_PASSWORD"
kubectl -n acip create secret generic acip-app "--from-literal=DATABASE_URL=mysql+pymysql://acip:$($env:ACIP_DB_PASSWORD)@mysql/acip?charset=utf8mb4" "--from-literal=ACIP_SECRET_KEY=$env:ACIP_SECRET_KEY"
kubectl -n acip create secret generic acip-minio "--from-literal=MINIO_ROOT_USER=$env:ACIP_MINIO_ACCESS_KEY" "--from-literal=MINIO_ROOT_PASSWORD=$env:ACIP_MINIO_SECRET_KEY"
kubectl apply -f infrastructure/kubernetes/acip.yaml
kubectl -n acip rollout status deployment/mysql
kubectl -n acip rollout status deployment/minio
kubectl -n acip rollout status deployment/acip
kubectl -n acip port-forward service/acip 8000:8000
```

Open `http://127.0.0.1:8000`. The default storage class provisions separate volumes for MySQL and MinIO. Use a different host port, such as `8011:8000`, when Compose is already using port 8000.

To demonstrate recovery, save a resume and run `kubectl -n acip rollout restart deployment/acip`. Wait for readiness and restart port forwarding if needed. Reopen the saved resume to verify persistence. The monitoring reference files are in `infrastructure/monitoring/`.

For manual scaling, run `kubectl -n acip scale deployment/acip --replicas=2` and check both pods are ready. With a functioning metrics server, apply `infrastructure/kubernetes/hpa.yaml` to demonstrate CPU-based scaling. Apply `infrastructure/kubernetes/ingress.yaml` on clusters with the NGINX ingress controller and configure `acip.local.test` to resolve to its external address. Port forwarding works for the standard local walkthrough.
