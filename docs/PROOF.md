# Recorded runs

All on 2026-12-24, one Mac, from ledger commit `29d967627fb8d871b7ca617ccf9af3a0933511ad`. No paid calls. Money spent: $0.

## 1. Kill test, 14:28 Central. Written first, in the commit "Write the kill test before running it"
`python analysis/kill_test.py`, exit 0

| Rule | Cases | Accepted | Agent's number | Both | Second AI's lead |
|---|---|---|---|---|---|
| Strict | 1,800 | 1,003 | 0.574 | 1,094 | +0.001 (-0.038 to +0.041) |
| Main | 1,751 | 1,421 | 0.570 | 1,094 | +0.096 (+0.040 to +0.153) |
| Loose | 1,800 | 1,778 | 0.457 | 1,094 | +0.048 (-0.056 to +0.159) |
| Main, no agent comment | 794 | 465 | 0.518 | 412 | +0.141 (+0.072 to +0.209) |

Alive: the agent never passed 0.65. The second AI's lead held under one of the three definitions, which was the least the test allowed.

The first attempt to run it stopped with an error before printing any number: the reader split a record at a `---` inside a value. The definitions did not change.

## 2. Second set, opened after the commit "Freeze the questions, definitions and code before opening the second set"
Before that I knew the names of the eight repositories and what the team's post says about them: in most, the agent proposes to close about one issue in eight.

`python analysis/ledger.py second && python analysis/run.py second`

What Git shows about the order: the kill test was committed at 14:26:09, the freeze (`92286af`) at 14:31:00 and the second set's result (`55e1021`) at 14:31:42, so 42 seconds apart. The times are from my own computer, and the repository went to GitHub the next day, so no outside clock backs them. The second commit holds two result files and nothing else. The two commands below write them. Run again on 2026-12-26 with the ledger already on disk, they took 7 seconds and wrote the same files.

115 human-decided cases in 7 of the 8 repositories, 110 accepted. The agent's number scored 0.865 (0.714 to 0.986). The frozen limit was 0.65, so **Q1 failed**. The second AI led by +0.128 (-0.105 to +0.399): same direction, not settled.

## 3. Recount
`node checks/recount.mjs first` and `second`: 90 and 51 counts and scores, 0 different. The publisher's index: 2,558 and 526 proposals, 0 different.

## 4. What a strict review corrected
A reviewer recomputed everything from a fresh download on the same day. The headline numbers held. These did not, and the frozen files were left as they were:
- **A frozen check rested on a wrong reading.** `docs/RULES.md` check 5 took 245 cases as decided before the second AI had spoken. The ledger's date is that of its latest check. `python checks/verdict_history.py` opens the team's index as it stood before each close: 243 of the 245 already had a verdict, and the other 2 were not in that index. The check is dropped. In its place: with only verdicts dated before the decision, 847 cases, the lead is +0.088 (+0.025 to +0.150).
- **Plain clicks were counted too high.** Of the 195, 39 were closed by a merged fix. The other 156 may be idle clicks. Without those the number scores 0.548 and people agreed 89% of the time. The frozen check, with all 195 out, gave 0.549 and 91%.
- **122 decisions are missing from the frozen count.** A person posted the agent's comment and a bot closed the issue again. With them: 1,873 cases, 0.567, and 84% against 79%. The second set has 10 more, and 0.876.
- **People in the second set: 10, not 12.** The frozen run counted a person once per repository. 9 of the 10 also decided on VS Code.

## 5. The text test, 2026-12-25
Can a model that reads the same proposal do better than the agent's number? The plan ([AFTER_PLAN.md](AFTER_PLAN.md)) and then the code were committed before any model ran. `python analysis/text.py`, `text_gpu.py` on one rented A100 (at most 21.9 GB, 35 minutes, shared with other jobs), then `python analysis/after.py`.

The text of each case is the record as it stood at the last commit before the decision. In none of them did the text change afterwards. 3 cases were dropped: 2 whose stored review is later than the decision, 1 with no earlier version. The last decision learned from is September 29 and the first test case was reviewed on October 1.

| Test | Cases | Not accepted | Agent's number | Main model | Main model's lead | Word counts' lead |
|---|---|---|---|---|---|---|
| **VS Code, later cases** | 826 | 168 | 0.546 | 0.590 | +0.044 (-0.020 to +0.107) | +0.079 (+0.014 to +0.145) |
| Same kind of reason only | 826 | 168 | 0.541 | 0.552 | +0.011 (-0.060 to +0.083) | +0.018 (-0.057 to +0.091) |
| Plain clicks left out | 749 | 92 | 0.555 | 0.506 | -0.049 (-0.132 to +0.037) | -0.008 (-0.093 to +0.073) |
| Strict definition | 826 | 374 | 0.524 | 0.596 | +0.072 (+0.016 to +0.129) | +0.038 (-0.019 to +0.096) |
| Learned again each month | 1,124 | 210 | 0.562 | 0.615 | +0.053 (-0.014 to +0.120) | +0.077 (+0.013 to +0.140) |
| Decided before the first automatic close | 187 | 18 | 0.494 | 0.696 | +0.202 (-0.005 to +0.407) | +0.243 (+0.063 to +0.421) |
| Decided after it | 639 | 150 | 0.555 | 0.573 | +0.018 (-0.051 to +0.085) | +0.059 (-0.009 to +0.129) |
| Second set | 115 | 5 | 0.865 | 0.542 | -0.323 (-0.663 to +0.014) | -0.370 (-0.725 to +0.044) |

**By the rule in the plan: no better than the agent.** The main model's lead has a range that crosses 0, and resampling the people it is -0.075 to +0.134. The language model that was only asked scored 0.532 (0.485 to 0.581). The kind of reason alone scored 0.610 (0.570 to 0.650).

What a reader should know:
- The penalty picked for the main model was the strongest on the list, so it gives nearly every case the same chance. That is why its calibration curve is flat. I looked at the other four after the run, which was not in the plan: the score lies between 0.579 and 0.606.
- The plan said every account name would be taken out. "copilot", "zsh" and "unknown" are accounts too, and were kept because in these texts they mean the product, the shell and the plain word. This was changed before any model ran.
- Word counts would have passed the rule, and so would the kind of reason alone. The plan named the main model first, so neither decides.
- VS Code release numbers stay in the texts, so a model can still guess roughly when a case was written.
- The language model put 70% of its weight on yes or no on average, and the rest on other first words. Its score uses only the share between the two.
- `checks/recount.mjs` reads the outcomes again and compares every pair for all four models on both sets: 15 values, 0 different.

## 6. What a second strict review added, 2026-12-26
Found after the first version of the paper was finished. The paper marks it with a double dagger, apart from the frozen question. `python checks/prompt_history.py`, then `python analysis/after.py`. `checks/recount.mjs` counts 74 of these values again: 0 different.
- **29 prompt versions.** Every record carries the hash of the prompt that made it. Among the 17 versions with at least 30 proposals, the share at 90% or more runs from 11% (38 proposals, August 25 to 31) to 96% (127 proposals, September 19 and 20). By kind of reason, first version against second: duplicates 20% of 10 and 98% of 59, already fixed 67% of 3 and 98% of 43, judgement 0% of 25 and 88% of 25.
- **One wording of the rule.** The team has published the prompt since August 17. 14 of the 15 versions used since then can be read, and they made 2,696 of the 3,433 proposals. The paragraph on what the confidence means is the same in all 14.
- **After the first automatic close,** the newest prompt scores 0.623 (0.526 to 0.719) on 209 decisions, 41 not accepted, and the older ones 0.504 (0.449 to 0.559) on 501. The difference is +0.119 (+0.009 to +0.232). I picked this split after seeing the data.
- **Other bars.** The gap in the share accepted is 21.9 points at 80% (people resampled: 11.2 to 33.9, only 96 decisions below), 12.3 at 85% (4.1 to 22.6) and 7.0 at 95% (2.7 to 11.0). At 90% it is 5.5 (−0.2 to 11.8).
- **A frozen question I had not reported.** Q5, the share at 90% or more by month, for the second set: 95% in August and between 97% and 100% in every month after. No climb there.
- **`analysis/your_log.py` was too sure.** With 3 accepted and 150 refused it printed `Score 1.000` and no warning. It now warns on the smaller of the two groups, refuses a bar above 1, and leaves out dates it cannot read for certain.

## 7. Calibration and what a bar buys, 2026-12-26
Added last. Every number above was known, no plan was written first and no limit was set, so this describes the data and tests nothing. The paper marks each number from it with a double dagger. The definitions of a decision and of accepted are the frozen ones.

`python analysis/calibration.py`, about two minutes on a laptop, writes `results/calibration.json`. `node checks/recount_calibration.mjs` works the point values out again from the equations: 299 values, 0 different.

| Set | Cases | Calibration error | An exact number stays under | Brier score | Skill against always saying the average |
|---|---|---|---|---|---|
| VS Code | 1,751 | 0.100 (0.083 to 0.119) | 0.020 | 0.161 | -0.051 (-0.076 to -0.026) |
| Before the first automatic close | 1,041 | 0.058 (0.038 to 0.081) | 0.029 | 0.132 | +0.031 (0.000 to +0.060) |
| After it | 710 | 0.171 (0.142 to 0.202) | 0.027 | 0.203 | -0.158 (-0.203 to -0.118) |
| Plain clicks left out | 1,594 | 0.046 (0.032 to 0.062) | 0.021 | 0.099 | -0.016 (-0.038 to +0.006) |
| Second set | 115 | 0.027 (0.009 to 0.065) | 0.052 | 0.039 | +0.060 (-0.184 to +0.094) |

What a reader should know:
- The ranges resample groups of related cases. The ledger has one record per issue, but 354 of the 1,751 cases share an original issue or a fixing commit with another case. That leaves 1,526 groups.
- With 45 people the ranges that resample people are more than twice as wide. The error before the first automatic close is then no longer clearly above chance.
- The number of checks (147, 414 and so on) takes the share seen in this data as the true one, and asks how many random checks settle it 8 times in 10.
- The bars were tried in steps of one point from 80% to 99%. No bar up to 98% bought 90% on VS Code.
- The sheet for a second reader was drawn on the same day with a fixed seed. Every link leads to an issue that is still there. Nobody had filled it in that day. On 2026-12-29 the answers of five readers were scored once with `analysis/agreement.py report`: 85 of 96 the same, kappa 0.770 (0.627 to 0.894), 4 not sure.

## 2026-12-26 15:14 PASS command: `node checks/recount.mjs first`
Commit: e380e9d
Exit 0 in 1 s
```
{
  set: 'first',
  checked: 90,
  different: 0,
  proposals_in_index: 2558,
  index_rows_that_differ: 0
} and 8 of the text test
```
