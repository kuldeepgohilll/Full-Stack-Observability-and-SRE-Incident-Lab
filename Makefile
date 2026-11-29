.PHONY: help up down logs test validate load fault-latency fault-errors fault-reset drill dashboards k8s-up k8s-down chaos-latency chaos-kill chaos-orders chaos-stop
help:           ## list targets
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'
up:             ## start app + full observability stack (docker compose)
	docker compose up -d --build
	@echo "Grafana http://localhost:3000 | Prometheus :9090 | Alertmanager :9093 | alert-sink :5001 | gateway :8080"
down:           ## stop and remove everything
	docker compose down -v
logs:           ## tail all service logs
	docker compose logs -f --tail=50
test:           ## unit + end-to-end tests (no Docker needed)
	python -m pytest -q
validate:       ## test + promtool/amtool config checks (if installed)
	bash scripts/validate.sh
load:           ## 60 s of 20 rps against the gateway, prints SLI numbers
	python loadgen/loadgen.py --url http://localhost:8080 --rps 20 --duration 60
fault-latency:  ## [compose] inject 400 ms latency into inventory
	curl -s -XPOST localhost:8083/admin/fault -H 'content-type: application/json' -d '{"latency_ms":400,"error_rate":0}'
fault-errors:   ## [compose] make 30% of inventory requests fail
	curl -s -XPOST localhost:8083/admin/fault -H 'content-type: application/json' -d '{"latency_ms":0,"error_rate":0.3}'
fault-reset:    ## [compose] remove injected faults
	curl -s -XPOST localhost:8083/admin/fault -H 'content-type: application/json' -d '{"latency_ms":0,"error_rate":0}'
drill:          ## [compose] timed baseline -> fault -> recovery run, logs UTC timeline for the postmortem
	bash scripts/drill.sh
dashboards:     ## regenerate Grafana dashboard JSON from tools/gen_dashboards.py
	python tools/gen_dashboards.py
k8s-up:         ## [kind] cluster + image + stack + Chaos Mesh
	bash scripts/kind-up.sh
k8s-down:
	kind delete cluster --name sre-lab
chaos-latency:  ## [k8s] Chaos Mesh: 400 ms network delay on inventory
	kubectl apply -f deploy/chaos/02-network-latency-inventory.yaml
chaos-kill:     ## [k8s] Chaos Mesh: kill inventory pods every minute
	kubectl apply -f deploy/chaos/01-pod-kill-inventory.yaml
chaos-orders:   ## [k8s] Chaos Mesh: orders pods unavailable for 2 min
	kubectl apply -f deploy/chaos/03-pod-failure-orders.yaml
chaos-stop:     ## [k8s] remove all experiments
	-kubectl delete -f deploy/chaos/ --ignore-not-found
