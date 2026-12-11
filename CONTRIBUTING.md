# Contributing

1. Branch from `main`; keep changes small and reviewable.
2. Run the full local gate before pushing:

   ```bash
   make install && make test && make coverage
   make scan-secret && make scan-fs   # local binaries per docs/03
   ```

3. Open a pull request against `main`. CI re-runs tests, Gitleaks, Sonar
   (when configured), Trivy and the central gate. **Never** bypass a failed
   check with `continue-on-error`, threshold edits, or allowlists without a
   documented, reviewed reason (docs/09-security-gates.md).
4. Never commit `.env`, tokens, keys, or generated reports. Use clearly fake
   fixture values only, and run `make simulate-secret` instead of committing
   a "test secret" to history.
5. Update the matching doc in `docs/` in the same PR — docs must describe
   the implementation as it actually is.
