# Sure of Itself

When an AI agent says it is 90% sure, should you let it act alone?

The VS Code team publishes what its issue agent proposed, how sure the agent said it was, and what people then did. This repository measures whether that number tells you which proposals people accept.

![The same 90% bar: 40% of the agent's proposals clear it in July, 93% in December](docs/media/ours-vs-theirs.png)

The first doubt was the team's own. They checked about 90 confident proposals and wrote that ["Proposals at 0.95 were wrong as often as proposals at 0.9"](https://code.visualstudio.com/blogs/2026/12/10/vscode-sweeper). What is new here: a count over their whole public ledger, rules frozen before a second set was opened, and a test of whether the text of a proposal says more than the number does.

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
| Python | draws a blind sheet for a second reader and scores it with Cohen's kappa | [analysis/agreement.py](analysis/agreement.py) |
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

The file needs a header with `confidence` (0 to 1), `accepted` (1 or 0) and, if you have it, `date`. It says so when there are too few disagreements to trust the score.

## How often is it wrong?

- A person doing something else is not proof that the agent was wrong. This measures agreement, not truth.
- Up to 156 of the 330 disagreements may be a plain Close click on GitHub, which may mean nothing. Without them people agreed 89% of the time and the number scored 0.548.
- The frozen rule misses 122 decisions where a person posted the agent's comment and a bot closed the issue again. With them the score is 0.567.
- A second AI did better than the number in the main version (0.625 against 0.529 on 1,094 cases). Under the strict definition the lead is gone.
- One agent, one company, 45 people. In the smaller projects, 10 people, 9 of them the same.
- With the plain clicks left out the calibration error is 0.046 and not 0.100.
- No second person has checked the outcomes yet. `labels/second_reader.csv` holds a hundred links for that, with no hint of what the agent said. It is empty today.

## Where things are

- `docs/KILL_TEST.md` and `docs/RULES.md`: the definitions, each committed before the run it governs. The last section of the paper says how they were made
- `docs/AFTER_PLAN.md`: the plan for the text test, committed before it ran
- `docs/PROOF.md`: the runs, with dates, and what a later review corrected
- `analysis/`: the definitions as code, the statistics, one command per result file
- `results/`: every count
- `labels/`: the empty sheet for a second reader, and how to fill it
- `paper/`: LaTeX, figures, and a place for one drawing made by hand (`paper/hand/README.md`)

## Data

The ledger is [egamma/vscodesweeper-state](https://github.com/egamma/vscodesweeper-state). It is public and has no licence, so nothing from it is copied here. The script downloads it to `.raw/`, which git ignores. Account names become numbers as each record is read.

Fonts: Familjen Grotesk (OFL) in the figures. The text of the paper is set in the style file's Times.

## Licence

MIT, see [LICENSE](LICENSE). It covers the code and text in this repository. It does not cover the ledger, which belongs to its publisher and has no licence.

The repository is called lie-factor after an earlier idea, a chart study that this work replaced on December 24, 2026.
