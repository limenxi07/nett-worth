# 15. Run checks automatically on GitHub

Status: ready-for-agent
Blocked by: 13
Slice: 1
Spec: `.scratch/mvp/spec.md`, section 8.2
Needs from owner: GitHub repository; agree before the first push

## What to build

Run the free tests on every change.

## Acceptance criteria

- [ ] Rule, pipeline, privacy, field visibility and type checks run on every pull request
- [ ] Browser tests at 375 px run too
- [ ] A failing check is shown on the pull request
- [ ] No secrets are needed, and the paid AI evaluation does not run automatically

## Comments

**24 December 2026: the first part was done early, agreed by the owner.** The rest still waits for ticket 13.

- **Done:** `.github/workflows/checks.yml` runs `make test` and `make typecheck` on every push to any branch, with no secrets and no AI calls.
- **Still to do:** privacy and field visibility checks, and browser tests at 375 px.
- **Git routine changed:** ticket branches are pushed and must pass before `main` is updated. See `CLAUDE.md`.

**24 December 2026: notes from ticket 13.** `npm run build` already checks for Internal fields and for review text, names or photos in the repository (`nettworth/private_fields.py`), so GitHub's checks run both. The refresh's own test needs no internet and takes about 10 seconds.
