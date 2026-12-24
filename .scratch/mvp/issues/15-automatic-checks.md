# 15. Run checks automatically on GitHub

Status: done
Blocked by: 13
Slice: 1
Spec: `.scratch/mvp/spec.md`, section 8.2
Needs from owner: GitHub repository; agree before the first push

## What to build

Run the free tests on every change.

## Acceptance criteria

- [x] Rule, pipeline, privacy, field visibility and type checks run on every pull request
- [x] Browser tests at 375 px run too
- [x] A failing check is shown on the pull request
- [x] No secrets are needed, and the paid AI evaluation does not run automatically

## Comments

**24 December 2026: the first part was done early, agreed by the owner.** The rest still waits for ticket 13.

- **Done:** `.github/workflows/checks.yml` runs `make test` and `make typecheck` on every push to any branch, with no secrets and no AI calls.
- **Still to do:** privacy and field visibility checks, and browser tests at 375 px.
- **Git routine changed:** ticket branches are pushed and must pass before `main` is updated. See `CLAUDE.md`.

**24 December 2026: notes from ticket 13.** `npm run build` already checks for Internal fields and for review text, names or photos in the repository (`nettworth/private_fields.py`), so GitHub's checks run both. The refresh's own test needs no internet and takes about 10 seconds.

**24 December 2026: finished.** Ticket 13 is still open only for the owner's first full run, which this did not need.

- **Already there:** ticket 13's build brought the privacy and visibility checks and the 72 browser tests (36 at 375 px, in Chrome and Safari engines) to GitHub.
- **Added:** the checks also run on pull requests, on the result of merging. The build and the browser tests are separate steps, so a privacy failure is no longer shown as a browser test failure. A pull request's branch is checked twice, once for the push and once for the pull request.
- **Each kind of check was broken on purpose, in a copy:** a nett price rule, an opening hours rule, putting old data back after a failed build, Python types, app types, a made-up review-text field, an Internal field, and a page too wide for a phone. All were caught, except the first.
- **Surprise: no test read the real `charges.yaml`.** With GST at 8% every test passed, though every nett price would have been wrong. `tests/test_menus.py` now uses the real file through `load_rates` in `nettworth/menus.py`, so it must give $11.99 for a $10.00 "++" dish. If the rates really change, update the prices in that test too.
- **Not tested:** the figures in `limits.yaml`. No test reads the real file. `make refresh` prints its cost first.
- **Shown on a pull request:** [pull request 1](https://github.com/limenxi07/nett-worth/pull/1) had GST at 8% and a made-up review-text field. Both jobs failed there, each for its own reason. It was closed without merging and its branch deleted.
- **Surprise: one job was cut off at 15 minutes** because Ubuntu's package server was very slow. It passed that step when run again. That step now stops after 5 minutes. If it happens again, run the failed job again.
- **Nothing on GitHub stops a merge while checks fail.** The routine in `CLAUDE.md` does: wait for the checks, then update `main`.
