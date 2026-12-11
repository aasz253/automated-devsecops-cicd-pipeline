# 05 — SonarQube Explained

## What it is

SonarQube (self-hosted **Community Build**, LGPL) and SonarCloud (SaaS,
now "SonarQube Cloud") run **static application security testing (SAST)**
plus code-quality analysis: bugs, vulnerabilities, security hotspots,
code smells, duplication, and coverage — by parsing your code and applying
thousands of rules *without running it*.

**Honest limit:** SAST sees patterns, not every flaw. It will not reliably
find business-logic abuse, broken access control in every framework idiom,
or runtime/config issues. That is why this pipeline layers SAST with tests,
secret scanning and CVE scanning instead of trusting any one of them.

## How analysis works (the flow you must be able to draw)

```text
CI runner ── sonar-scanner (reads sonar-project.properties, sources, coverage.xml)
        ──HTTPS POST (SONAR_TOKEN)──▶ SonarCloud/SonarQube server
server ── runs engines/sensors per language, stores issues, evaluates Quality Gate
CI     ── action waits for Quality Gate ── PASSED/FAILED ──▶ job exit code ──▶ security gate
```

The scanner is mostly a *reporter*: it uploads source + metrics; the server
does the analysis. Coverage comes from pytest (`reports/coverage.xml`,
configured via `sonar.python.coverage.reportPaths`).

## Vocabulary

- **Vulnerability** — a rule-confirmed flaw that can be exploited (e.g. SQL
  injection pattern). Blocks via the Quality Gate.
- **Security hotspot** — code that looks dangerous and needs human review
  (e.g. a password field, a redirect). Not automatically a vulnerability.
- **Bug / code smell** — reliability / maintainability issues.
- **Quality Gate** — a pass/fail policy evaluated server-side after analysis
  (e.g. "no new vulnerabilities, coverage on new code ≥ 80%"). The pipeline
  fails unless the gate is **PASSED**.
- **New code** — diff vs the main branch; gates usually focus there so old
  projects can ratchet quality instead of boiling the ocean.

## Which Sonar here — and why (verified at planning time)

| | SonarCloud Free/OSS | SonarQube Community (self-hosted) |
|---|---|---|
| Runs in GitHub-hosted CI? | **Yes** (hosted) | Only with a reachable server (self-hosted runner or exposed host) |
| Cost | Free: public projects unlimited (OSS plan adds branch/PR analysis); private ≤50k LOC, main-branch-focused, preset gates | Free/open-source; full server you operate |
| Custom Quality Gates | No on Free | Yes |
| Local resource cost | ~zero | ~2 GB+ RAM, Postgres, slow start — optional profile here (`docker-compose.sonar.yml`) |

**This project uses SonarCloud as the CI gate** and ships the local Community
compose only as an optional learning exercise. A local SonarQube at
`localhost:9000` is unreachable from GitHub-hosted runners — pretending
otherwise is the most common broken tutorial pattern.

## Setup (your 5-minute checkpoint — needs your SonarCloud account)

1. Sign in at <https://sonarcloud.io> with GitHub; create an organization
   (free plan is fine for a public repo).
2. Create a project by importing this repository (or create it manually and
   note its **project key**).
3. Generate a token: My Account → Security → Generate token (`sonar-token`).
4. In the GitHub repo: Settings → Secrets and variables → Actions:
   - Secret: `SONAR_TOKEN` = the token.
   - Variable: `SONAR_ORGANIZATION`, variable: `SONAR_PROJECT_KEY`.
5. Push any change. The `sonar` job activates (it is skipped until the
   variables exist) and the security gate flips from "not-configured →
   BLOCK" to evaluating the real Quality Gate.

Until step 4, CI **fails closed at the gate** — deliberately. Silencing that
would mean shipping without SAST while claiming otherwise.

## Interpreting results

Open the project in SonarCloud: **Measures** (coverage, duplication),
**Issues** (filter by severity/type; vulnerabilities and hotspots first),
**Quality Gate** status at the top. Fix code, push, and the gate
re-evaluates. Never lower gate conditions just to merge — if a condition is
wrong, change it in a reviewed PR with a reason (doc 09).

## Configuration in this repo (`sonar-project.properties`)

`sonar.sources=app`, `sonar.tests=tests`, exclusions for venv/reports/docs,
`sonar.python.version=3.12`, coverage path `reports/coverage.xml`. The
workflow adds organization/project key and waits for the Quality Gate.

## Troubleshooting

| Symptom | Likely cause / fix |
|---|---|
| Sonar job skipped, gate BLOCK "not-configured" | Variables/secrets from setup above not set |
| `Not authorized` / 401 | Wrong/expired `SONAR_TOKEN`, or org/key mismatch |
| Coverage shows 0% | `test` artifact not downloaded into `reports/` before scan, or path mismatch |
| Gate FAILED on old issues | Default gate focuses on new code; check which condition failed in the UI before touching code |
| Local server OOM/slow | Expected on <2 GB free RAM — use SonarCloud for CI; local Community is a learning profile only |
