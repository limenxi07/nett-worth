# 33. Audit until only trivial bugs are left, improve the workflow, and reach 99% accuracy

Status: ready-for-agent
Blocked by: 23, 29, 32
Slice: 4
Spec: `.scratch/mvp/spec.md`, all of it
Needs from owner: Agree the AI calls before accuracy work starts, check a sample of real answers by hand, and decide anything that would change a rule in the spec

## What to build

Repeat rounds of audit and fix. Each round, a new Opus agent audits the repository, the live website and the workflow, then what it found is fixed and put online. The rounds have three aims:

1. **Bugs:** find and fix them until only trivial ones are left.
2. **Workflow:** make the way data is collected, read, checked, corrected and published more reliable, with less waste and less work for the owner.
3. **Accuracy:** raise every accuracy goal to 99%, and improve the app until it meets them.

## How a round works

1. **Audit.** Start a new agent on `opus` that has seen nothing of earlier rounds. Give it the spec, `CLAUDE.md`, the glossary and ADRs, and the list of decisions and limits the owner has accepted. Do not give it earlier findings or say what was just fixed. It changes nothing.
2. **Check.** Reproduce each finding before fixing it. Record the ones that are not real, and why.
3. **Fix.** Fix every finding that is not trivial, with a test that fails without the fix where possible. Then make the workflow and accuracy improvements worth doing, largest effect first. Something other than the auditor does this.
4. **Land it.** Follow "Git and GitHub" in `CLAUDE.md`, so that the next round audits what is live.

**Stop** when a round finds no bugs or only trivial ones, no workflow improvement worth making, and every accuracy goal is met or the owner has accepted why it is not. Do at least 2 rounds, even if the first finds little.

| Level | Meaning |
|---|---|
| Serious | Wrong price, rating, hours, voucher, aircon or travel answer; private or Internal data made public; a security hole; data lost; money or AI calls spent without agreement; a main task cannot be done |
| Ordinary | A feature does not do what the spec says, breaks in one engine or size, fails an accessibility rule in ticket 27, or instructions that do not work |
| Trivial | Wording, spacing or tidiness that misleads nobody and breaks nothing |

If unsure between two levels, use the higher one.

## Workflow

Follow the data from collection to the live site, and look for:

- mistakes that could reach the site without anything noticing, and a check that would catch them
- steps done by hand that could be automatic, and steps that are easy to forget or do in the wrong order
- AI calls, credit or time spent on work that changes nothing
- things the owner is asked about that the app could settle, and things it settles that the owner should see
- the same for how tickets are built, tested, reviewed and put online

Say what each improvement gains, measured before and after where possible. Prefer removing a step to adding one.

## Accuracy goals

Every pass mark becomes 99%. Scores are from `eval/report.md`, `eval/mrt.md` and `eval/journeys.md` on 29 December 2026.

| What | Score now | Old mark | New mark |
|---|---|---|---|
| Generated menus, clean and distorted | 100% of 330 prices | 95% and 85% | 99% each |
| Real menu photos | 90.4% agreement on 747 prices | 90% agreement | 99% of prices right |
| Restaurants' websites | 98.7% agreement on 868 prices | 90% agreement | 99% of prices right |
| Freebie and low-detail reviews | 100% of 20 | 90% | 99% |
| Dish opinions, SemEval-2014 | 89.5% of 275 | 80% | 99% |
| Dish opinions, DimABSA | 93.9% of 443 | 80% | 99% |
| Dish opinions, trial places | 77.3% agreement on 1346 | None | 99% of opinions right |
| Aircon, answers other than Unknown | 12 of 13, and 7 Unknown | 85% | 99% |
| Date night | 19 of 20 | 80% | 99% |
| Train times within 5 minutes of OneMap | 97% of 200 | 98% | 99% |
| Whole journeys within 10 minutes of OneMap | 94 of 100 | 80% | 99% |

Rules that keep a 99% honest:

- **Raise the marks first,** in the spec, the code and the reports, before improving anything. Most will then say "Fail". That is expected.
- **Never lower a mark, or loosen what counts as right, to pass.** This includes the 5 and 10 minute limits and how dishes are matched.
- **Test enough examples.** 99% cannot be shown on 20. It takes about 300 with none wrong to be 95% sure that at least 99% are right, so small sets must grow first. Report the number right, the number tested and the range the true score is likely to be in.
- **Agreement is not accuracy.** Two models can be wrong in the same way. For real menus and trial places' dishes, find the right answers by having a person check a random sample without seeing the AI's answer.
- **Use new examples for the final score.** The kept-aside examples have been scored before. Draw new ones before improving anything, and use them once, at the end.
- **"Unknown" is not a way to pass.** Report it beside every score. It may not rise just to lift the accuracy.
- **If 99% cannot be reached,** the report keeps saying "Fail" and why, with the best score. Only the owner can accept that.

## Acceptance criteria

- [ ] Every round covers the code, tests, data files, server functions, connector, documents and live site, at phone size and on a wide screen, in Chrome and Safari engines
- [ ] Every round looks for wrong answers, security, privacy, accessibility, missing and error states, and promises in the spec that are not kept
- [ ] Each round is logged below: its date, the commit audited, the number of findings at each level, what was fixed, and what was not real
- [ ] At least 2 rounds were done, each by a new Opus agent
- [ ] The last round found no Serious or Ordinary bugs
- [ ] Every round reviewed the workflow, and each improvement made is logged with what it gained
- [ ] The spec, the evaluation code and the reports use the 99% marks in the table above
- [ ] Every test set is large enough to show 99%, or the report says that it is not
- [ ] Every goal is met on new examples, or the owner has accepted the reason in writing below
- [ ] Trivial bugs that were left are listed

## Comments

**29 December 2026: added by the owner's request,** after user testing and before the first full run (ticket 13).

- **Audits must not spend anything:** no Apify credit, `make refresh`, `make eval` or other command that makes AI calls. If a finding needs one, ask the owner.
- **Accuracy work does need AI calls.** `make eval` takes 143, and more when a prompt changes. Reading everything stored again takes about 800. Before starting, agree a total with the owner, then stop and ask before going over it. New reviews or photos for larger test sets also cost Apify credit.
- **Be gentle with the live site and OneMap.** No load tests, and check request limits on the local server.
- Never change a test, pass mark or set-aside example to make a finding go away. `eval/mrt.md` already says "Failed", at 194 of 200: that is known, not new.
- **Opus reads the same files as the agent that wrote them,** so it can share its blind spots. No findings does not prove there are no bugs.
- There is no limit on rounds. After every 5, tell the owner how many bugs each found, so they can stop if it is no longer worth the Pro plan's allowance.
- Send no reports through the live form (ticket 29) without telling the owner. Test it locally with a stand-in for GitHub.
- Ticket 24's README may come later. If so, check it on its own when it is done.

**29 December 2026: workflow and 99% accuracy added.** Asked for by the owner.

- **Some goals may not reach 99% honestly.** People labelled SemEval-2014 and DimABSA, and some of their labels are wrong or debatable. Date night is a matter of taste. OneMap is itself an estimate, and its answer includes buses the app does not look for. For each of these, first study the misses to find the highest score that is possible, then tell the owner before spending many AI calls on it.
- **Left as they were:** the goals in section 10 of the spec for how many places have a rating, menu price or aircon answer. They measure how much is known, not how much is right, and raising them would reward guessing. The comparison with 10 real receipts there is also unchanged.
- **The rules inside the app are not accuracy goals,** such as "Order this" needing 70% positive opinions, or aircon evidence needing 80% to agree. Change them only if that makes answers more often right, and with the owner's agreement.
