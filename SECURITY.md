# Security Policy

## Reporting a vulnerability

This is a teaching/demo application and is **not** production software.
If you find a security issue in the pipeline or app code, open a private
vulnerability report via GitHub (Security → Report a vulnerability) rather
than a public issue. Never include real credentials, tokens, or personal
data in any report or commit.

## How secrets are handled here

- Configuration secrets come from the environment (GitHub Actions Secrets in
  CI, untracked `.env` locally) — never from source code.
- Gitleaks scans the working tree **and full git history** on every push/PR.
- CI logs/reports are redacted (`--redact`); discovered values are never printed.
- If a real credential is ever committed: **rotate/revoke it first**, then
  purge history — deleting the file in a later commit is not enough
  (see docs/06-gitleaks-explained.md).

## Supported version

Only `main` is supported. Dependency updates arrive via Dependabot PRs and
merge only after the full security gate passes.
