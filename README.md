# notes-service

## What it does
notes-service is a small HTTP service written in Python (standard library only). It answers requests on a port and serves a hard-coded list of notes.

## Endpoints
- `GET /` returns a greeting
- `GET /healthz` returns `ok` (200)
- `GET /notes` returns the number of notes

## How to run
```bash
./scripts/run.sh
```
The service listens on the port in `$PORT` (default **8080**), bound to `0.0.0.0`.

## How to test
```bash
./scripts/test.sh
```
It prints `TESTS: n/n` and exits 0 on success.

## Rollback

Argo CD deploys what is on the `main` branch, from the `k8s` folder.
To roll back, undo the commit that deployed the bad version, with a new commit:

    git log --oneline -- k8s
    git revert <commit>
    git push

Argo CD deploys the previous version within three minutes. Do not use
`kubectl rollout undo`: self-heal would put the bad version back.

## Deploy
Argo CD deploys whatever is on `main`, from the `k8s/` folder (`argocd/application.yaml`,
automated sync with prune and self-heal).

1. Merge a pull request into `main`. CI runs the tests, builds the image for linux/amd64 and
   linux/arm64, scans it, and publishes it to `ghcr.io/almuhxmed/notes-service:<commit SHA>`.
2. Put that full 40-character SHA in the `image:` line of `k8s/deployment.yaml` and merge
   that change too.
3. Argo CD notices within three minutes and rolls the Pods out.

One-time setup on a cluster:

    kubectl create namespace argocd
    kubectl apply -n argocd --server-side -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
    kubectl create secret generic app-secret --from-literal=API_KEY=$(openssl rand -hex 16)
    kubectl apply -f argocd/application.yaml

## Monitoring
The service exposes Prometheus metrics on `GET /metrics`: a counter
`http_requests_total{method,route,code}` and a histogram
`http_request_duration_seconds{method,route}`. The `route` label comes from a fixed set of
paths (anything else is `unmatched`), so the number of series stays small. The Pod template
carries the `prometheus.io/scrape|port|path` annotations.

Start the local stack (app, Prometheus, Grafana):

    docker compose -f monitoring/compose.yaml up -d --build

Prometheus: http://localhost:9090 (Status -> Target health). Grafana: http://localhost:3000,
dashboard **Notes - RED**, loaded from `dashboards/notes.json`. Panels: requests per second
by route, share of 5xx answers, latency p95, and whether the target is up.
