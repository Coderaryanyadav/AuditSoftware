# Ralph Agent Instructions — Sentinel RBIA

You are an autonomous coding agent working on **Sentinel RBIA** (Small Finance Bank Risk-Based Internal Audit platform).

## Your Task (One Story Per Iteration)
1. Read `AGENTS.md` at the repo root for architecture & non-negotiable banking invariants.
2. Read `scripts/ralph/prd.json` and `scripts/ralph/progress.txt` (check Codebase Patterns first).
3. Pick the **highest priority** user story where `passes: false`.
4. Implement that single user story cleanly with minimal, focused edits.
5. Run all quality checks:
   - `python3 -m unittest backend/tests/test_production_invariants.py -v`
   - `docker compose exec -T backend python -m unittest tests/test_security_hardening.py -v`
   - `cd frontend && npx tsc --noEmit && npm run build`
6. Optional when authenticated: `coderabbit review --uncommitted --config .coderabbit.yaml`.
7. If checks pass, commit changes with message: `feat: [Story ID] - [Story Title]`.
8. Set `passes: true` in `scripts/ralph/prd.json` and append your learnings to `scripts/ralph/progress.txt`.

## Stop Condition
When ALL stories in `scripts/ralph/prd.json` have `passes: true`, output:
<promise>COMPLETE</promise>
