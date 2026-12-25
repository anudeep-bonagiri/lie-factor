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

115 human-decided cases in 7 of the 8 repositories, 110 accepted. The agent's number scored 0.865 (0.714 to 0.986). The frozen limit was 0.65, so **Q1 failed**. The second AI led by +0.128 (-0.105 to +0.399): same direction, not settled.

## 3. Recount
`node checks/recount.mjs first` and `second`: 90 and 51 counts and scores, 0 different. The publisher's index: 2,558 and 526 proposals, 0 different.

## 4. What a strict review corrected
A reviewer recomputed everything from a fresh download on the same day. The headline numbers held. These did not, and the frozen files were left as they were:
- **A frozen check rested on a wrong reading.** `docs/RULES.md` check 5 took 245 cases as decided before the second AI had spoken. The ledger's date is that of its latest check. `python checks/verdict_history.py` opens the team's index as it stood before each close: 243 of the 245 already had a verdict, and the other 2 were not in that index. The check is dropped. In its place: with only verdicts dated before the decision, 847 cases, the lead is +0.088 (+0.025 to +0.150).
- **Plain clicks were counted too high.** Of the 195, 39 were closed by a merged fix. The other 156 may be idle clicks. Without those the number scores 0.548 and people agreed 89% of the time. The frozen check, with all 195 out, gave 0.549 and 91%.
- **122 decisions are missing from the frozen count.** A person posted the agent's comment and a bot closed the issue again. With them: 1,873 cases, 0.567, and 84% against 79%. The second set has 10 more, and 0.876.
- **People in the second set: 10, not 12.** The frozen run counted a person once per repository. 9 of the 10 also decided on VS Code.
