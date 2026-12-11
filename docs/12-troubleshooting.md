# 12 — Troubleshooting

| # | Symptom | Cause | Diagnose → Fix |
|---|---|---|---|
| 1 | `docker: command not found` | Docker not installed | doc 03 §2 (needs interactive sudo) |
| 2 | `permission denied … Docker daemon socket` | not in `docker` group / no re-login | `id` must list `docker`; log out/in; or use `sudo docker …` temporarily |
| 3 | `Cannot connect to the Docker daemon` | daemon stopped | `sudo systemctl start docker` |
| 4 | Gitleaks: `fatal: not a git repository`, 0 commits | scanning before `git init`/clone | run inside a clone; CI uses `fetch-depth: 0` |
| 5 | Gitleaks finds nothing for a "known" fake key | wrong format/length, hex-only low entropy, or an allowlisted example (`EXAMPLEKEY`) | doc 06 simulation journey; use realistic high-entropy fake in `/tmp` only |
| 6 | Trivy: `unknown flag: --input` + usage dump | Trivy ≥0.77 removed `--input` | use positional target: `trivy fs <path> --format json …` |
| 7 | Trivy first run very slow | downloading vuln DB (few hundred MB) | wait once; cache in `~/.cache/trivy`; CI caches via action |
| 8 | pytest collection error in a copied tree | tests resolve `scripts/` relative to repo root | copy/run from repo root (gate tests use `parents[2]`) |
| 9 | `ModuleNotFoundError` in CI but fine locally | different Python (CI pins 3.12) or unpinned drift | use `requirements-dev.txt`; check `pip install` step log |
| 10 | Sonar job *skipped*, gate BLOCK `not-configured` | `SONAR_ORGANIZATION` variable unset | doc 05 setup; this is fail-closed **by design** |
| 11 | Sonar 401 / project not found | bad `SONAR_TOKEN`, org/key mismatch | regenerate token; copy exact org+key from SonarCloud |
| 12 | Sonar coverage 0% | coverage artifact path wrong | workflow downloads `test-report` to `reports/`; verify `sonar.python.coverage.reportPaths` |
| 13 | Gate BLOCK `Trivy report missing` | scan job failed before upload, or artifact name mismatch | check `container-scan` logs/artifacts; gate intentionally fails closed |
| 14 | Publish job skipped on PR | by design (event guard) | publish only on `push` to `main` |
| 15 | GHCR push `denied` | job lacks `packages: write`, or push attempted from fork PR | check job permissions block; fork PRs must never publish |
| 16 | `curl /health` connection refused | app down or wrong port | `make staging-logs`; `ss -ltnp \| grep 8000`; compose env |
| 17 | App exits: `APP_SECRET_KEY must be set…` | staging/production without secret | set it in `.env` (local) / Actions Secret (CI) — never commit it |
| 18 | Port 8000 already in use | another app/dev server running | stop it or set `APP_PORT` |
| 19 | Actions minutes exhausted | private repo on Free plan | make repo public (this project has no real secrets) or optimise concurrency/caching |
| 20 | Dependabot PR failing gate | bumped dep introduced vuln/breakage | that's the gate working — update further or pin back with a note |

General method: reproduce locally with the same pinned versions
(`make test`, `make scan-secret`, `make scan-fs`, `make gate`), read the
*first* error (later lines are usually consequences), and fix forward —
never silence a check to make output green.
