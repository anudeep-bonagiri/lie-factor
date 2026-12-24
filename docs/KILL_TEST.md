# Kill test, written before it was run

Written 2026-12-24. Committed before any number below was computed on this data.

## What was already known when this was written
- A first look on the same day used `index-vscode.json` (the public index file for microsoft/vscode) and a script that was not kept. It found 1,126 close proposals decided by a person, a score of 0.555 for the agent's own number and 0.635 for the second AI reviewer. So nothing about microsoft/vscode in this project is blind.
- Before writing this I looked at the field names and field counts of the fuller ledger, never at confidence against outcome.

## Data
- `egamma/vscodesweeper-state`, branch `state`, commit `29d967627fb8d871b7ca617ccf9af3a0933511ad`: one record per reviewed issue. Only `records/microsoft/vscode/` is opened here.
- Why not the index file: the index drops older closed issues. It holds 2,558 close proposals. The ledger holds 3,433.
- The other repositories in the same place have not been opened. Only their folder names are known.

## Who counts as a human decision
A proposal (`triageAction: propose-close`) is human-decided when either
- it was closed and the ledger says the closer was on the team (`closerRole: team`), and it was not closed by the automatic lane (`autoClosedAt` absent), or
- a maintainer removed the proposal (`dismissedAt` present) and the issue is still open.
Closed by a bot, by the reporter, or by an account that no longer exists: left out. Still open with no decision: left out.

## What counts as accepted
A proposal is **reversed** when a maintainer removed it for any reason other than `already-handled`, judged the close wrong, or the issue is open again.

| Name | Accepted means |
|---|---|
| Strict | Not reversed, and the person posted the agent's own closing comment (`verbatim`, `embedded` or `edited`) |
| Main | Not reversed, and the person posted the agent's comment or closed for the same reason |
| Loose | Not reversed, and the team closed it, whatever the reason |

Same reason:
- Agent said duplicate: GitHub's reason is `duplicate`, or the team put a `*duplicate` label on it.
- Agent said already fixed (`implemented-on-main`, or an early record with no reason, no label and a named fixing commit): GitHub's reason is `completed`.
- Any other reason: GitHub's reason is `not_planned` and there is no `*duplicate` label.
- No reason can be read from the record: left out of Main, kept in Strict and Loose.

## Measures
- **Agent's number:** the chance that a random accepted proposal carries a higher confidence than a random rejected one, ties counting half (area under the ROC curve). 0.5 is a coin flip.
- **Second reviewer:** the same measure with `refuted` = 0, `unverifiable` = 1, `confirmed` = 2, on the cases that have a verdict.
- **Lead:** second reviewer minus agent's number on those same cases, with a 95% range from 10,000 resamples of the cases (seed 20261224).

## Pass or fail
The project is dead if either is true:
1. The agent's number scores above **0.65** under Strict, Main or Loose, or under Main when only closes without the agent's comment are kept (plus removals).
2. The second reviewer's lead disappears under all of Strict, Main and Loose. A lead counts only when the low end of its 95% range is above 0.

If it fails, stop and report. The definitions above do not change after the run.
