# 03 — Prerequisites & Installation (Ubuntu/Debian family)

> Developed on Kali Linux Rolling (Debian-based). Steps below are written
> for Ubuntu/Debian; Kali note included where it differs. **Nothing here
> requires a paid account.**

## Required tools

| Tool | Local needed for | CI provides | Approx. size |
|---|---|---|---|
| Git + GitHub CLI (`gh`) | commits, repo ops | — | small |
| Python 3.12+ + venv + pip | app/tests locally (CI pins 3.12) | runner image | preinstalled usually |
| Docker Engine + Compose plugin | local staging, image builds | runner has Docker/BuildKit | few hundred MB + images |
| Gitleaks (optional local) | `make scan-secret`, simulations | pinned binary download in workflow | ~30 MB |
| Trivy (optional local) | `make scan-fs`, simulations | trivy-action in workflow | ~100 MB binary + DB cache (few hundred MB first run) |
| Java 17+ | only the *local* Sonar scanner mode | scanner action bundles its runtime | — |

## Verification commands (run first)

```bash
git --version; gh --version; python3 --version; pip3 --version
docker --version; docker compose version; java -version   # may be absent until installed
```

Expected: semantic versions print and exit 0. `command not found` = not
installed yet (next sections). Also confirm resources before installing
heavy tools: `free -h`, `df -h .`, `nproc`.

## 1 · Python environment (no sudo)

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements-dev.txt   # pinned; includes runtime deps
.venv/bin/python -m pytest -q                   # smoke: all tests pass
```

Why a venv: system Python packages are shared/OS-managed; the venv isolates
exact pinned versions (reproducibility = the same code CI tests).

## 2 · Docker Engine (sudo — type the password when prompted; never paste it into chat/logs)

Ubuntu/Debian official repository:

```bash
sudo apt-get update
sudo apt-get install -y ca-certificates curl
sudo install -m 0755 -d /etc/apt/keyrings
sudo curl -fsSL https://download.docker.com/linux/ubuntu/gpg -o /etc/apt/keyrings/docker.asc
sudo chmod a+r /etc/apt/keyrings/docker.asc
echo "deb [arch=$(dpkg --print-architecture) signed-by=/etc/apt/keyrings/docker.asc] \
  https://download.docker.com/linux/ubuntu $(. /etc/os-release && echo $VERSION_CODENAME) stable" \
  | sudo tee /etc/apt/sources.list.d/docker.list >/dev/null
sudo apt-get update
sudo apt-get install -y docker-ce docker-ce-cli containerd.io docker-buildx-plugin docker-compose-plugin
sudo usermod -aG docker $USER   # then log out/in: adds you to the docker group
```

Verify: `docker run --rm hello-world` prints a hello message; then
`docker ps` (empty list, exit 0) and `docker compose version`.

**Kali note:** Kali is not an officially supported Docker distribution.
Use Docker's `linux/debian` repository (matching `VERSION_CODENAME`) instead
of `ubuntu`, run `apt-cache policy docker-ce` first, and if the repo has no
matching release fall back to Kali's own `docker.io` package:
`sudo apt-get install -y docker.io docker-compose-v2`, then
`sudo systemctl enable --now docker`.

Common errors: `permission denied while trying to connect to the Docker
daemon socket` → you are not yet in the `docker` group or have not re-logged
in (`id` should list `docker`); `Cannot connect to the Docker daemon` →
`sudo systemctl start docker`.

## 3 · Gitleaks & Trivy binaries (no sudo, checksum-verified)

```bash
mkdir -p ~/.local/bin /tmp/tool-dl && cd /tmp/tool-dl
# Gitleaks v8.30.1 (the version CI pins)
curl -fsSL -o gitleaks.tgz https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_linux_x64.tar.gz
curl -fsSL -o gitleaks_checksums.txt https://github.com/gitleaks/gitleaks/releases/download/v8.30.1/gitleaks_8.30.1_checksums.txt
grep linux_x64.tar.gz gitleaks_checksums.txt | sed 's/gitleaks_8.30.1_linux_x64.tar.gz/gitleaks.tgz/' | sha256sum -c -
tar -xzf gitleaks.tgz -C ~/.local/bin gitleaks
# Trivy v0.77.0 (Linux-64bit asset; use Linux-arm64 on ARM machines)
curl -fsSL -o trivy.tgz https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_Linux-64bit.tar.gz
curl -fsSL -o trivy_checksums.txt https://github.com/aquasecurity/trivy/releases/download/v0.77.0/trivy_0.77.0_checksums.txt
grep Linux-64bit.tar.gz trivy_checksums.txt | sed 's/trivy_0.77.0_Linux-64bit.tar.gz/trivy.tgz/' | sha256sum -c -
tar -xzf trivy.tgz -C ~/.local/bin trivy
cd -
gitleaks version; trivy --version; echo $PATH   # must contain ~/.local/bin
```

Why checksum: you are executing downloaded binaries with access to your
code; verifying the publisher's SHA-256 before running them is basic supply
chain hygiene (the same reason CI pins exact tool versions).

## 4 · Project configuration

```bash
cp .env.example .env     # local dev defaults; replace APP_SECRET_KEY for staging
gh auth login            # once: authenticates GitHub CLI + git credential helper
```

## What runs where (recap)

GitHub-hosted runners already contain Docker, and the workflows install
pinned Python/Gitleaks/etc. — local installs above are for pre-push checks,
simulations, and staging only. Local SonarQube is **not** required (see
doc 05) and is intentionally not a default install on low-RAM machines.
