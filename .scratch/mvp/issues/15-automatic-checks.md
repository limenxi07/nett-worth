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
