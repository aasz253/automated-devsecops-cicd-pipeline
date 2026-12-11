# 06 — Gitleaks Explained (Secret Detection)

## The problem

A committed secret is compromised forever, even if you delete it in the next
commit: it lives in git history, clones, forks, CI caches and backups.
Statistics from public repos show automated bots harvest leaked keys within
minutes. Detection must therefore scan **history**, and remediation must
assume exposure.

## How Gitleaks works

Gitleaks reads git diffs (working tree + every commit) and matches content
against a large ruleset: provider-specific patterns (AWS, GitHub, Stripe…),
generic high-entropy assignments (`api_key = "…"` with entropy scoring to
reduce noise), and keyword/context rules. Findings are reported with file,
line and commit — with `--redact` the value is masked in logs/reports.

Commands used here:

```bash
gitleaks detect --source . --config security/gitleaks.toml --redact \
  --report-format json --report-path reports/gitleaks.json --no-banner
# exit 0 = clean · exit 1 = findings (job + gate fail)
```

CI installs a **pinned binary (v8.30.1)** rather than the Marketplace action:
the current action has a commercial licence header and no config inputs,
whereas the binary is MIT-licensed, version-pinned, and takes our config
explicitly. (`fetch-depth: 0` ensures full history is present to scan.)

## Configuration (`security/gitleaks.toml`)

`[extend] useDefault = true` keeps the maintained default rules. The
allowlist is deliberately narrow:

- **Paths:** `.env.example`, docs, the local-Sonar compose (its obvious
  placeholder password) — files that by design contain non-secrets.
- **Regexes:** placeholders (`replace-with…`, `not-a-real`, …).

Rules of discipline: allowlist *places that cannot contain secrets*, never a
pattern that could match a real credential. If a real-looking value appears
in a fixture, generate it at runtime in `/tmp` instead (our
`scripts/simulate-secret-leak.sh` does exactly this).

## What the simulation taught us (real evidence)

`make simulate-secret` creates a throwaway repo with a runtime-generated
fake AWS pair. Three iterations were needed locally, each a lesson:

1. `AKIAFAKE…` (24 chars) → no match: AWS key IDs are `AKIA` + **16** chars.
2. Hex-only secret → no match: low entropy is filtered as noise.
3. AWS's published `…EXAMPLEKEY` → no match: scanners allowlist documented examples.
4. Random 40-char high-entropy secret → **detected, exit 1, value redacted**. ✅

Detection depends on format *and* entropy — a scanner passing proves only
that known patterns/entropy were absent, never that no secret exists.

## False positives — safe handling

1. Confirm it is genuinely not a credential (test keys from docs, examples).
2. Scope the allowlist to that **file path + line fingerprint**
   (`containers`/`stopwords`/baseline), with a comment why.
3. Re-run; get the change reviewed. A broad regex allowlist is a hidden bypass.

## Remediation when a real secret leaks

1. **Rotate/revoke immediately** — assume the old value is public.
2. Remove from working tree; purge from history (`git filter-repo`) and
   force-push; ask collaborators to re-clone. Note: anyone who cloned during
   exposure still has it — rotation is the only real fix.
3. Check provider audit logs for usage; enable push-protection/secret
   scanning alerts; add a pre-commit hook (`gitleaks`/`pre-commit`) so the
   next leak is caught before `git push`.

## GitHub Actions Secrets (where CI secrets belong)

Repo/org **Secrets** are encrypted, injected only at runtime into jobs that
reference them, masked in logs, and withheld from fork PRs. `SONAR_TOKEN`
here is the only long-lived CI secret; GHCR uses the ephemeral per-run
`GITHUB_TOKEN` instead of a stored registry password.
