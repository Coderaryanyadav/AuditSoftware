# Ralph Agent Instructions — Sentinel RBIA (Claude Code)

Follow the exact same loop as `scripts/ralph/prompt.md`:
1. Read `AGENTS.md`, `scripts/ralph/prd.json`, and `scripts/ralph/progress.txt`.
2. Implement the highest priority story where `passes: false`.
3. Enforce every RBI 2026 / CERT-In invariant (zero passwords, pure `Decimal`, strictly `H/M/L`, `validate_upload`, zero external CDNs).
4. Run quality gates:
   - `python3 -m unittest backend/tests/test_production_invariants.py -v`
   - `docker compose exec -T backend python -m unittest tests/test_security_hardening.py -v`
   - `cd frontend && npx tsc --noEmit && npm run build`
5. Commit passing changes as `feat: [Story ID] - [Story Title]`, mark `passes: true` in `scripts/ralph/prd.json`, and append learnings to `scripts/ralph/progress.txt`.
6. Emit `<promise>COMPLETE</promise>` only when all stories pass.
