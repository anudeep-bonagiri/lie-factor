# Sure of Itself

When an AI agent says it is 90% sure, should you let it act alone?

The VS Code team publishes what its issue agent proposed, how sure the agent said it was, and what people then did. This repository measures whether that number tells you which proposals people accept.

![The same 90% bar: 40% of the agent's proposals clear it in July, 93% in December](docs/media/ours-vs-theirs.png)

The first doubt was the team's own. They checked about 90 confident proposals and wrote that ["Proposals at 0.95 were wrong as often as proposals at 0.9"](https://code.visualstudio.com/blogs/2026/12/10/vscode-sweeper). What is new here: a count over their whole public ledger, rules frozen before a second set was opened, and a test of whether the text of a proposal says more than the number does. The closest earlier study, [Koohestani and others, 2025](https://arxiv.org/abs/2510.22614), compared the internal probabilities of code completion models with what developers accepted. This one looks at the confidence an agent states in words, for an action on work that belongs to other people.

- **Page:** https://anudeepb.tech/hackathon/csai
- **Paper:** [gallery/sure-of-itself.pdf](gallery/sure-of-itself.pdf)
- **Slides:** [gallery/slides.pdf](gallery/slides.pdf)

## What came out

| | VS Code | Smaller projects, same agent |
|---|---|---|
| Decisions by people | 1,751 | 115 |
| Accepted when it said 90% or more | 83% | 97% |
| Accepted when it said less | 77% | 2 of 4 |
| Score of its number (0.5 is a coin flip, 1 is perfect) | 0.570 | 0.865 |
| 95% range | 0.536 to 0.605 | 0.714 to 0.986 |
| Calibration error (0 is perfect) | 0.100 | 0.027 |

I looked at VS Code first, so those numbers are a finding and not a test. The questions and the code were frozen before eight smaller projects were opened, with a limit of 0.65. Seven of them had decisions. **My main result failed there.** Only 5 of the 115 decisions went against the agent, so that result is thin as well.

The 0.570 hides two periods. Until a bot began closing issues in late October the number scored 0.654. After that, 0.545. I knew this before the freeze.

Could a model that reads the same proposals do better? It was not shown to. After learning from 703 earlier decisions it scored 0.590 on 826 later ones, where the agent's number scored 0.546. The 95% range of its lead is -0.020 to +0.107. The plan was committed before the run.

On VS Code the share of proposals at 90% or more went from 40% in July to 93% in December. The same bar did not mean the same thing.

**The prompt kept changing, and its rule for 90% did not.** Every record names the version of the prompt that made it, and the 3,433 proposals come from 29 versions. From August 25 to 31, under one version, 11% of 38 proposals were at 90% or more. On September 19 and 20, under another, it was 96% of 127. The team has published its prompt since August 17, 14 of the 15 versions used since then, and the paragraph that says what 0.9 means is word for word the same in all 14 ([checks/prompt_history.py](checks/prompt_history.py)). The jump is there among duplicates alone too, from 20% of 10 to 98% of 59. The issues were different ones, so this does not prove that the prompt caused it.

## What to do with the number instead

This part was worked out last, after every other result was known, so it describes this data and tests nothing.

- **Count what the bar buys.** On VS Code a 90% bar bought 83%. With no bar at all people accepted 81%.
- **Check a random sample first.** About 147 checks above the bar settle that it does not buy 90% on VS Code. On the smaller projects about 89 settle that it does.
- **Count again every month.** Up to the end of October people had accepted 86% above the bar. In November they accepted 77%.
- **If you need a percentage, use your own log.** From August on, the share accepted so far was as good a forecast as the agent's number.

## Which file does what

| Tool | Job | File |
|---|---|---|
| Python | downloads the ledger at one fixed commit and reads it | [analysis/ledger.py](analysis/ledger.py) |
| Python | decides what counts as a human decision, and as accepted | [analysis/rules.py](analysis/rules.py) |
| NumPy | area under the ROC curve, and the resamples behind each range | [analysis/stats.py](analysis/stats.py) |
| NumPy, SciPy | calibration error, Brier score, what each bar buys and how many checks it needs | [analysis/calibration.py](analysis/calibration.py) |
| Python | draws a blind sheet of 100 cases for other readers and scores it with Cohen's kappa | [analysis/agreement.py](analysis/agreement.py) |
| Node.js | counts everything again from the written definitions | [checks/recount.mjs](checks/recount.mjs), [checks/recount_calibration.mjs](checks/recount_calibration.mjs) |
| PyTorch, Transformers | run Qwen3-Embedding-8B and Qwen3-32B (in 4 bits) over the proposals | [analysis/text_gpu.py](analysis/text_gpu.py) |
| scikit-learn | learns from earlier decisions and scores later ones | [analysis/text_models.py](analysis/text_models.py) |
| matplotlib | draws the charts from the results files | [paper/figures.py](paper/figures.py) |
| LaTeX | the paper in the NeurIPS 2026 preprint layout, with every result filled in by a script | [paper/fill.py](paper/fill.py) |

## Run it

Needs `uv`, `node`, `git`, `pdftotext`, pdfLaTeX and `curl` for the paper, Google Chrome for `make slides`, and the GitHub CLI `gh` for `make text`.

```
make setup      # Python packages
make numbers    # downloads the ledger at one fixed commit, writes results/
make paper      # figures and PDF
make slides     # slides as a PDF, printed with Chrome
make check      # tests, the recount, every number in the paper, the page and the slides
```

The text test needs a GPU once: `make text` writes the texts to `.raw/text/`, `analysis/text_gpu.py` runs on the GPU, and its two output files go back into `.raw/text/`. Without them `make numbers` keeps the saved result.

`make paper` downloads the official NeurIPS style file from neurips.cc into `paper/style/`, which git ignores. The file has no licence text, so it is not copied here. The paper was not submitted to NeurIPS.

`make check` counts everything a second time with separate programs (`checks/recount.mjs` and `checks/recount_calibration.mjs`) and compares the publisher's own index file. It also looks for any account name from the ledger in these files.

## Score your own agent

```
python analysis/your_log.py decisions.csv --bar 0.9
```

The file needs a header with `confidence` (0 to 1), `accepted` (1 or 0) and, if you have it, `date`. It says so when there are too few disagreements, or too few agreements, to trust the score.

## How often is it wrong?

- A person doing something else is not proof that the agent was wrong. This measures agreement, not truth.
- Up to 156 of the 330 disagreements may be a plain Close click on GitHub, which may mean nothing. Without them people agreed 89% of the time and the number scored 0.548.
- The gap of 5.5 points could be zero: when the 45 people are resampled it runs from −0.2 to 11.8.
- The bar at 90% is one choice. At 85% the gap is 12.3 points, and at 80% it is 21.9, with only 96 decisions below. The prompt asks for a close only at high confidence, so 95% of the decisions are at 80% or more, and that holds the score down.
- After the bot began closing issues, the newest prompt scored 0.623 on 209 decisions and the older ones 0.504 on 501. So "0.545 after that" is a mix as well.
- The share at 90% did not climb in the smaller projects. It began there in August and was between 95% and 100% every month.
- The 93% is of proposals to close. Of all 2,925 answers in December, 41% were at 90% or more.
- The agent changed under the hood. The ledger names copilot as the engine for 3,378 proposals and codex for 55. The team's post names GPT-6.1 Sol for the first review and Claude Opus 5.5 for the second.
- The frozen rule misses 122 decisions where a person posted the agent's comment and a bot closed the issue again. With them the score is 0.567.
- A second AI did better than the number in the main version (0.625 against 0.529 on 1,094 cases). Under the strict definition the lead is gone.
- One agent, one company, 45 people. In the smaller projects, 10 people, 9 of them the same.
- With the plain clicks left out the calibration error is 0.046 and not 0.100.
- Five other people read 100 of the outcomes, 20 each, with no hint of what the agent or the rules said. They agreed with the rules on 85 of the 96 they could judge (kappa 0.77, 0.63 to 0.89). Each case was read once, and they took 5 to 16 minutes for 20 cases. The university was not asked whether this needs a review.

## Where things are

- `docs/KILL_TEST.md` and `docs/RULES.md`: the definitions, each committed before the run it governs. The last section of the paper says how they were made
- `docs/AFTER_PLAN.md`: the plan for the text test, committed before it ran
- `docs/PROOF.md`: the runs, with dates, and what later reviews corrected
- `analysis/`: the definitions as code, the statistics, one command per result file
- `results/`: every count
- `labels/`: the 100 cases with the readers' answers, how they were asked, and which readers count
- `paper/`: LaTeX, figures, and a place for one drawing made by hand (`paper/hand/README.md`)

## Data

The ledger is [egamma/vscodesweeper-state](https://github.com/egamma/vscodesweeper-state). It is public and has no licence, so nothing from it is copied here. The script downloads it to `.raw/`, which git ignores. Account names become numbers as each record is read.

Fonts: Familjen Grotesk (OFL) in the figures. The text of the paper is set in the style file's Times.

## Licence

MIT, see [LICENSE](LICENSE). It covers the code and text in this repository. It does not cover the ledger, which belongs to its publisher and has no licence.

The repository is called lie-factor after an earlier idea, a chart study that this work replaced on December 24, 2026.
