# Cloud Platform Operations Lab

A small, deployable Python service and infrastructure reference implementation for practicing the operational building blocks of a cloud platform. It is intentionally domain-neutral and focuses on repeatable delivery, observability, API health, and recovery-ready configuration.

## What it demonstrates

- A dependency-free Python HTTP service with health, readiness, version, platform-status, and Prometheus-compatible metrics endpoints.
- Container delivery with a non-root image, Docker Compose, and a health check.
- Kubernetes manifests for a deployment, service, ingress, horizontal autoscaling, network policy, and Prometheus monitoring and alert rules.
- Terraform configuration that models the AWS primitives commonly used by a container platform, including ECR, CloudWatch Logs, and a least-privilege workload role.
- GitHub Actions that runs unit tests, validates Terraform formatting, and verifies a container build.
- A concise operational runbook for investigation, rollback, and routine readiness checks.

## Architecture

```text
External caller
      |
   Ingress
      |
Kubernetes Service ---> Python Platform API ---> /healthz  /readyz  /metrics
      |                                           |
      +--> Prometheus scrape --> Alert rules       +--> structured JSON logs

Terraform provisions supporting AWS resources for image storage and logging.
```

## Run locally

Requirements: Python 3.11+ or Docker.

```bash
python -m unittest discover -s tests -v
python -m service.app
```

Then visit:

```text
http://localhost:8080/healthz
http://localhost:8080/readyz
http://localhost:8080/api/v1/platform/status
http://localhost:8080/metrics
```

Or start the container:

```bash
docker compose up --build
```

## Deploying the reference configuration

The Kubernetes resources are illustrative and expect an existing cluster plus an ingress controller and Prometheus Operator when the optional monitoring manifests are applied.

```bash
kubectl apply -f k8s/configmap.yaml
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/ingress.yaml
kubectl apply -f k8s/hpa.yaml
kubectl apply -f k8s/networkpolicy.yaml
```

The Terraform folder is a reviewed starting point for AWS platform primitives. It is deliberately not applied by this repository and does not contain credentials or production values.

```bash
cd terraform
cp terraform.tfvars.example terraform.tfvars
terraform init
terraform fmt -check
terraform validate
```

## Operational notes

- `/healthz` confirms the process is alive.
- `/readyz` is intended for load balancers and returns `503` when `PLATFORM_READY=false`.
- `/metrics` exposes request and error counters in Prometheus text format.
- Each request emits structured JSON logs to make filtering and incident investigation easier.
- See [docs/runbook.md](docs/runbook.md) for troubleshooting and recovery guidance.

## Scope

This is a learning and portfolio project. Terraform and Kubernetes manifests are production-oriented examples, not a claim that AWS resources have been provisioned or operated in a production account.
