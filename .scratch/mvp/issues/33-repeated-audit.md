# 33. Audit the repository and website until only trivial bugs are left

Status: ready-for-agent
Blocked by: 23, 29, 32
Slice: 4
Spec: `.scratch/mvp/spec.md`, all of it
Needs from owner: Decide anything that would change a rule in the spec

## What to build

Repeat rounds of audit and fix. Each round, a new Opus agent audits the repository and the live website, then the problems it found are fixed and put online.

## How a round works

1. **Audit.** Start a new agent on `opus` that has seen nothing of earlier rounds. Give it the spec, `CLAUDE.md`, the glossary and ADRs, and the list of decisions and limits the owner has accepted. Do not give it earlier findings or say what was just fixed. It changes nothing.
2. **Check.** Reproduce each finding before fixing it. Record the ones that are not real, and why.
3. **Fix.** Fix every finding that is not trivial, with a test that fails without the fix where possible. Something other than the auditor does this.
4. **Land it.** Follow "Git and GitHub" in `CLAUDE.md`, so that the next round audits what is live.

**Stop** when a round finds no bugs, or only trivial ones. Do at least 2 rounds, even if the first finds little.

| Level | Meaning |
|---|---|
| Serious | Wrong price, rating, hours, voucher, aircon or travel answer; private or Internal data made public; a security hole; data lost; money or AI calls spent without agreement; a main task cannot be done |
| Ordinary | A feature does not do what the spec says, breaks in one engine or size, fails an accessibility rule in ticket 27, or instructions that do not work |
| Trivial | Wording, spacing or tidiness that misleads nobody and breaks nothing |

If unsure between two levels, use the higher one.

## Acceptance criteria

- [ ] Every round covers the code, tests, data files, server functions, connector, documents and live site, at phone size and on a wide screen, in Chrome and Safari engines
- [ ] Every round looks for wrong answers, security, privacy, accessibility, missing and error states, and promises in the spec that are not kept
- [ ] Each round is logged below: its date, the commit audited, the number of findings at each level, what was fixed, and what was not real
- [ ] At least 2 rounds were done, each by a new Opus agent
- [ ] The last round found no Serious or Ordinary bugs
- [ ] Trivial bugs that were left are listed

## Comments

**29 December 2026: added by the owner's request,** after user testing and before the first full run (ticket 13).

- **Audits must not spend anything:** no Apify credit, `make refresh`, `make eval` or other command that makes AI calls. If a finding needs one, ask the owner.
- **Be gentle with the live site and OneMap.** No load tests, and check request limits on the local server.
- Never change a test, pass mark or set-aside example to make a finding go away. `eval/mrt.md` already says "Failed", at 194 of 200 against a 98% mark: that is known, not new.
- **Opus reads the same files as the agent that wrote them,** so it can share its blind spots. No findings does not prove there are no bugs.
- There is no limit on rounds. After every 5, tell the owner how many bugs each found, so they can stop if it is no longer worth the Pro plan's allowance.
- Send no reports through the live form (ticket 29) without telling the owner. Test it locally with a stand-in for GitHub.
- Ticket 24's README may come later. If so, check it on its own when it is done.
