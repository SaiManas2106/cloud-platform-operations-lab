# Platform Operations API Runbook

## Service checks

1. Check liveness with `GET /healthz`. A non-200 response means the process is unavailable and Kubernetes should restart the pod.
2. Check readiness with `GET /readyz`. A `503` means the service should be removed from traffic while the underlying dependency or configuration is investigated.
3. Inspect `GET /metrics` for request volume and the `platform_http_server_errors_total` counter.
4. Filter structured logs by the service name, path, status, and request completion message.

## Deployment verification

```bash
kubectl rollout status deployment/platform-operations-api
kubectl get pods -l app.kubernetes.io/name=platform-operations-api
kubectl describe deployment platform-operations-api
kubectl logs deployment/platform-operations-api --tail=100
```

After deployment, verify two available replicas, a successful readiness probe, and a successful metrics scrape before sending traffic through the ingress.

## Rollback

If the alert indicates no available replicas or the error counter rises after a rollout, pause feature delivery, inspect the deployment events and logs, then roll back to the last known-good replica set.

```bash
kubectl rollout undo deployment/platform-operations-api
kubectl rollout status deployment/platform-operations-api
```

Document the trigger, scope, mitigation, and follow-up action after the incident. This turns recurrent operational problems into automation or reliability improvements.
