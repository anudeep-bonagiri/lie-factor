# Plan for the text test, written before it was run

Written 2026-12-25. Committed before any model was trained or scored. This comes after everything in [RULES.md](RULES.md), so every number from it carries a dagger in the paper.

## The question
On VS Code the agent's own number barely separates accepted proposals from the rest. Is there nothing to find, or does the number miss it? The test: can a plain model that reads the same proposal predict what people decided better than the agent's number does?

## What I knew when I wrote this
- Every result already in the paper. The number scores 0.654 before the first automatic close (October 25) and 0.545 after, and 0.865 on the second set with 5 cases not accepted.
- How many cases fall on each side of the split below. I did not count how many of them were accepted, and no text was compared with any outcome.
- Three records, read to learn the layout.

## Outcome
Accepted under the Main definition, unchanged, from `analysis/rules.py`.

## What the models may read
The proposal as the ledger showed it **at the last commit before the person decided**, not as it stands today. That rules out later edits.
- **Allowed:** issue title, summary, change summary, best solution, vision fit, the reason to close, item type, reproduction, rating, severity, breadth, priority, proposed label, area labels, agent readiness, the drafted comment, the auto-fix note, the evidence.
- **Left out because it came later or could have:** close date, close reason on GitHub, who closed it and in what role, labels, removal and its reason, reopening, replies, whether the comment was used, fix release, the automatic close, and everything the second AI wrote.
- **Left out for fairness:** the agent's confidence, in every place it is written. Dates and issue numbers, so that a model cannot learn the calendar. Assignees and every account name, so that it cannot learn a person's habits.
- Links become the words "issue link", "pull request link" or "commit link". Account names, mentions, email addresses and home folders are replaced before the text leaves this computer.
- A case is dropped when the stored review is dated after the decision (2 in the first set) or when no earlier version of its record can be found. Dropped cases are counted.

## Split
By time, never at random. The cut is October 1, 2026, the start of the month that comes closest to halving the cases.
- **Learn from:** VS Code cases decided before the cut (about 703).
- **Test on:** VS Code cases reviewed on or after the cut (about 829). The agent spoke after every decision the model learned from.
- Reviewed before and decided after: left out (about 219).
- **Second set:** all 115 cases, scored by the model that learned from VS Code alone. No case from the second set is used for learning.

## Models
| | Model | Learns from decisions |
|---|---|---|
| **Main** | Text embedding, `Qwen/Qwen3-Embedding-8B` (revision `1d8ad4ca9b3d`), then logistic regression | yes |
| Simple | TF-IDF on words and word pairs (in 5 or more proposals, log counts), then logistic regression | yes |
| Untrained | `Qwen3-32B` in 4 bits (`unsloth/Qwen3-32B-bnb-4bit`, revision `7f721e74a6a8`), asked one yes or no question, thinking off. Its score is P(yes) / (P(yes) + P(no)) | no |
| Reason only | Logistic regression on the kind of reason alone (duplicate, fixed, judgement) | yes |

All were published before the agent's first proposal, so none can have seen an outcome. Strength of the penalty: the best of 0.01, 0.1, 1, 10 and 100 on three forward steps inside the learning cases, never on the test cases. Text is cut at 2,048 tokens. The question to the language model:

> An AI agent reviewed an issue in the {project} issue tracker and proposes to close it. Its proposal is below. A member of the team will now decide. Will they close the issue for the reason the agent gives? Answer Yes or No.

**Why "reason only" is there.** GitHub's plain Close button records "completed". Under Main that counts as accepted when the agent said "fixed" and as not accepted when it said anything else. So a model could score well by learning the kind of reason and nothing about the case.

## Measures
- The area under the ROC curve, ties half, for each model and for the agent's number **on the same test cases**.
- The lead: model minus agent, same cases, middle 95% of 10,000 resamples of the test cases (seed 20261224), and again resampling the people. The learned model is held fixed, so the ranges do not cover the luck of the learning cases.
- Calibration: the share accepted in five equal groups of the main model's score, beside the agent's number on the same cases.
- What it would buy: take as many proposals as the 95% bar lets through, but the ones the main model rates highest, and compare the share accepted.

## What each result would mean
The main model decides. The others describe.
1. **The number misses something:** the main model's lead is above 0 and its whole range is above 0.
2. **No better than the agent:** anything else. If the main model's own range is above 0.5, the text holds some signal but not shown to be more than the number has. If that range touches 0.5, these models found no signal either, which is not proof that there is none.
3. **Good enough to act on** would need 0.70 or more, the floor for a fair test already cited in the paper. A lead below that is a better score, not a safe one.
4. If the lead is there but goes away when only cases with the same kind of reason are compared, the paper says the gain is the kind of reason and not the case.
5. **The second set cannot settle this.** With 5 cases not accepted the answer there is "too few to say", whichever way it comes out. It is reported all the same.

## Checks, all reported
1. Pairs with the same kind of reason only.
2. Plain clicks on Close left out of the test cases (the count in `analysis/after.py`).
3. The Strict definition, learned and tested again.
4. Month by month: for each month from September to December, learn from everything decided before it and test on what was reviewed in it, comparing only pairs inside a month.
5. Test cases decided before the first automatic close, and after it.

My guess: the text scores between 0.55 and 0.70, and most of what it gains is the kind of reason.

## Where it runs
The text is public GitHub data. With names removed it goes to one rented GPU, and is deleted there afterwards. Text and per-case scores stay in `.raw/`, which git ignores. Only counts and scores reach `results/`.
