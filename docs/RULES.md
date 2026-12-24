# Rules, fixed before the second set was opened

Written 2026-12-24. The commit that adds this file also adds the code that applies it (`analysis/`). The second set of repositories was downloaded after that commit.

## What had already been seen
- **microsoft/vscode, all of it.** A first look at the public index file came before any rule was written. The kill test ([KILL_TEST.md](KILL_TEST.md)) and open exploration of the full ledger followed. Every microsoft/vscode number in the paper is therefore exploratory.
- **The second set: nothing but the folder names.** No record, count or index file of those repositories was opened.

What the exploration showed, so that nobody has to guess what shaped these rules: the agent's number scored 0.570 on 1,751 cases; it scored 0.654 on the 1,041 decided before the automatic closing started and 0.545 after; the second reviewer led by 0.096 under Main, by 0.001 under Strict; 195 of the 330 rejected cases were closed as `completed`, which is what GitHub's plain Close button records; and the share of proposals at 90% or more rose from 40% in July to 93% in December.

## Data
One commit of the public ledger: `egamma/vscodesweeper-state`, `29d967627fb8d871b7ca617ccf9af3a0933511ad`.
- **First set:** `microsoft/vscode`.
- **Second set:** `monaco-editor`, `vscode-eslint`, `vscode-languageserver-node`, `vscode-livepreview`, `vscode-pull-request-github`, `vscode-python-environments`, `vscode-python`, `vscode-remote-release`, pooled. `egamma/sweeper-sandbox` is a test repository and is left out.

## Definitions
Who counts as a human decision, what accepted means (Strict, Main, Loose), what a reversal is and what the same reason is: exactly as in [KILL_TEST.md](KILL_TEST.md), unchanged, and in code in `analysis/rules.py`. Main is the definition for every question below.

## Questions
| | Question | Measure |
|---|---|---|
| Q1 | Does the agent's stated confidence tell accepted proposals from rejected ones? | Area under the ROC curve, ties half |
| Q2 | Does a second AI that did not see the first one's work do better on the same cases? | Second reviewer's score minus the agent's, same cases |
| Q3 | What does a 90% bar buy? | Share accepted at 0.90 or more, minus share accepted below |
| Q4 | Is the number honest as a percentage? | Mean stated confidence minus share accepted |
| Q5 | Does the number keep its meaning over time? | Share of all proposals at 0.90 or more, by month of review. Description only |

Q1 and Q2 are the two main questions. The rest describe.

Ranges are the middle 95% of 10,000 resamples of the cases (seed 20261224). A second range resamples the people who made the decisions, because one person's decisions are alike.

## What would count as the same result on the second set
- Fewer than 100 human-decided cases under Main: the answer is "too few to say". The numbers are still printed.
- **Q1 holds** if the agent's number scores 0.65 or less. It holds **firmly** if the whole range is also below 0.70, the usual floor for an acceptable test. Above 0.65 it fails.
- **Q2 holds** if the lead is above 0 and its range stays above 0. A lead above 0 with a range that crosses 0 is "same direction, not settled". A lead of 0 or less fails.
- **Q3 and Q4** are reported with ranges. My guess: a gap under 10 points, and stated confidence above the share accepted.
- The pooled score can be fooled by repositories with different acceptance rates, so the score within repositories is printed next to it.

Whatever comes out is reported, including a failure.

## Checks on the result (first set, and second set where there are cases)
1. Strict and Loose.
2. Only closes without the agent's comment, plus removals.
3. Leave out closes that GitHub records as `completed` without the agent's comment when the agent gave another reason. That is the plain Close button, so it may say nothing about the reason.
4. Decided before, and after, the first automatic close.
5. Only cases where the second verdict was written after the person had closed the issue, so the person cannot have seen it.
6. Within the same review month, within the same kind of reason, and within the same person.

## Counting twice
`checks/recount.mjs` reads the same commit with a different program in a different language, applies the definitions again from this text, and scores by comparing every pair. The two must agree on every count, and on every score to 9 decimals. The publisher's own index file is the third source: every proposal in it must carry the same confidence, reason and outcome as the ledger, apart from issues that changed in between.
