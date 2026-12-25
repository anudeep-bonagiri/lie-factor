# Recorded runs

All on 2026-12-24, one Mac, from ledger commit `29d967627fb8d871b7ca617ccf9af3a0933511ad`. No paid calls. Money spent: $0.

## 1. Kill test, 14:28 Central. Written first in commit 30dc95b
`python analysis/kill_test.py`, exit 0

| Rule | Cases | Accepted | Agent's number | Both | Second AI's lead |
|---|---|---|---|---|---|
| Strict | 1,800 | 1,003 | 0.574 | 1,094 | +0.001 (-0.038 to +0.041) |
| Main | 1,751 | 1,421 | 0.570 | 1,094 | +0.096 (+0.040 to +0.153) |
| Loose | 1,800 | 1,778 | 0.457 | 1,094 | +0.048 (-0.056 to +0.159) |
| Main, no agent comment | 794 | 465 | 0.518 | 412 | +0.141 (+0.072 to +0.209) |

Alive: the agent never passed 0.65. The second AI's lead held under one of the three definitions, which was the least the test allowed.

The first attempt to run it stopped with an error before printing any number: the reader split a record at a `---` inside a value. The definitions did not change.

## 2. Second set, opened after commit 1da7d5b
Before that I knew the names of the eight repositories and what the team's post says about them: in most, the agent proposes to close about one issue in eight.

`python analysis/ledger.py second && python analysis/run.py second`

115 human-decided cases in 8 repositories, 110 accepted. The agent's number scored 0.865 (0.714 to 0.986). The frozen limit was 0.65, so **Q1 failed**. The second AI led by +0.128 (-0.105 to +0.399): same direction, not settled.

## 3. Recount
`node checks/recount.mjs first` and `second`: 68 and 45 counts and scores, 0 different. The publisher's index: 2,558 and 526 proposals, 0 different.
