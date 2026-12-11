.PHONY: install test coverage run scan-secret scan-fs gate report \
        docker-build staging-up staging-down staging-logs rollback \
        simulate-secret simulate-vuln clean

PY := .venv/bin/python
COMPOSE := docker compose -f docker/docker-compose.yml

install: ## Create venv and install pinned dev dependencies
	python3 -m venv .venv
	$(PY) -m pip install --upgrade pip
	$(PY) -m pip install -r requirements-dev.txt

test: ## Run unit + integration tests (exit code propagates)
	$(PY) -m pytest

coverage: ## Tests with XML coverage for Sonar (reports/coverage.xml)
	mkdir -p reports
	$(PY) -m pytest --cov=app --cov-report=xml:reports/coverage.xml --cov-report=term

run: ## Run the app locally (development defaults)
	$(PY) -m uvicorn app.main:app --host 127.0.0.1 --port 8000

scan-secret: ## Gitleaks over working tree + git history (redacted output)
	mkdir -p reports
	gitleaks detect --source . --config security/gitleaks.toml --redact --report-format json --report-path reports/gitleaks.json

scan-fs: ## Trivy filesystem scan (dependencies + config files)
	mkdir -p reports
	trivy fs --config security/trivy.yaml --format json --output reports/trivy-fs.json .

gate: ## Evaluate policy against last scan results (fails closed)
	$(PY) scripts/security-gate.py

report: ## Build reports/security-report.md from real tool outputs
	$(PY) scripts/generate-report.py

docker-build: ## Build the container image locally
	docker build -f docker/Dockerfile -t devsecops-demo:local .

staging-up: ## Deploy gated image locally (IMAGE_TAG=<sha> required by script)
	./scripts/deploy-local.sh

staging-down:
	$(COMPOSE) down

staging-logs:
	$(COMPOSE) logs -f --tail=100

rollback: ## Roll back staging (PREV_TAG=<sha>)
	./scripts/rollback-local.sh $(PREV_TAG)

simulate-secret: ## Phase 4 TEST 3: fake-secret detection in a throwaway repo
	./scripts/simulate-secret-leak.sh

simulate-vuln: ## Phase 4 TEST 4: Trivy flags a known-vulnerable dependency
	./scripts/simulate-vuln-dep.sh

clean:
	rm -rf .venv .pytest_cache .coverage htmlcov reports/coverage.xml
	find . -name __pycache__ -type d -not -path './.venv/*' -prune -exec rm -rf {} +
