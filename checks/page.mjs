// Do the page and the slides say what the results say, and is nobody's name in this repository?  node checks/page.mjs
import { execFileSync } from "node:child_process";
import fs from "node:fs";
const ROOT = new URL("..", import.meta.url).pathname, read = (p) => fs.readFileSync(ROOT + p, "utf8");
const N = JSON.parse(read("gallery/numbers.json")), first = JSON.parse(read("results/first.json")), second = JSON.parse(read("results/second.json"));
let bad = 0; const say = (ok, what) => { console.log((ok ? "ok   " : "FAIL ") + what); if (!ok) bad++; };

for (const file of ["index.html", "slides.html"]) {
  const html = read("gallery/" + file), marked = [...html.matchAll(/data-n="([^"]+)">([^<]*)</g)], wrong = marked.filter(([, k, v]) => N[k] !== v);
  say(marked.length > 5 && !wrong.length, `${file}: ${marked.length} marked numbers match the results` + (wrong.length ? ": " + wrong.map((w) => w[1]) : ""));
  const sheets = [...html.matchAll(/data-sheet="(\d+) (\d+)/g)].map((m) => m[1] + "/" + m[2]), want = { "100/17": Math.round(100 * (1 - first.bar.at_or_above.share)) === 17, "100/23": Math.round(100 * (1 - first.bar.below.share)) === 23, "115/5": second.rules.main.cases === 115 && second.rules.main.rejected === 5 };
  say(sheets.length && sheets.every((s) => want[s]), `${file}: the crosses add up (${sheets.join(", ")})`);
}
const said = new Set(Object.values(N).join(" ").replaceAll("\u2212", "-").match(/\d[\d,]*(?:\.\d+)?%?/g)), agreed = new Set(["90%", "95%", "0.5", "0.65", "0.9", "0.95", "80%", "85%", "6.1"]); // the bars, a coin flip, the frozen limit, the two scores in the team's own sentence, and a model's version
// the five readers: how many cases they answered, and kappa with its range to two places, from the one scoring run
const readers = JSON.parse(read("results/agreement.json")); for (const n of [readers.answered, ...[readers.kappa, ...readers.kappa_range].map((x) => x.toFixed(2))]) agreed.add(String(n));
for (const file of ["README.md", "docs/PROOF.md"]) {
  const got = read(file).replace(/`[^`]*`|\$\d+|https?:\/\/[^\s)]+/g, " ").match(/(?<![\w.:])(?:\d+\.\d+|\d+%|\d{1,3},\d{3}|\d{3})(?![\w])%?/g) ?? [], odd = [...new Set(got)].filter((x) => !said.has(x) && !agreed.has(x));
  say(got.length > 10 && !odd.length, `${file}: ${got.length} results quoted, all true` + (odd.length ? ": " + odd.join(", ") : ""));
}
const months = Object.values(first.months).map((m) => Math.round(m.share * 100));
for (const [file, from] of [["page.js", 1], ["slides.js", 0]]) { const got = [...read("gallery/" + file).matchAll(/\["[A-Z][a-z]{2}", (\d+)\]/g)].map((m) => +m[1]); say(got.length && got.join() === months.slice(from).join(), `${file}: the bars match (${got.join(", ")})`); }

const git = (args, input) => execFileSync("git", args, { cwd: ROOT + ".raw/ledger", input, maxBuffer: 2 ** 31 - 1 }).toString();
const one = git(["show", "29d967627fb8d871b7ca617ccf9af3a0933511ad:records/microsoft/vscode/items/330214.md"]);
say(/^confidence: 0\.95$/m.test(one) && /^closeReason: duplicate$/m.test(one) && /^verifyVerdict: confirmed$/m.test(one) && /^verifyCanonical: 133843$/m.test(one) && /^dismissedAt: /m.test(one) && !/^currentState: closed$/m.test(one), "the case on the page is in the ledger as told");

// Every account name in the ledger, looked for in every file this repository publishes.
const names = new Set();
for (const repo of [...first.repositories, ...second.repositories]) {
  const ids = git(["ls-tree", "-r", "--format=%(objectname)", "29d967627fb8d871b7ca617ccf9af3a0933511ad", `records/${repo}/items/`]);
  for (const m of git(["cat-file", "--batch"], ids).matchAll(/^(?:owner|\w+By): "?([^"\n]+)"?$/gm)) for (const n of m[1].split(", ")) if (/^[A-Za-z\d][A-Za-z\d-]{2,}$/.test(n)) names.add(n.toLowerCase());
}
for (const w of ["unassigned", "reporter", "author", "other", "none"]) names.delete(w); // values of the field, not accounts
for (const w of ["write", "curve", "str", "copilot", "zsh", "unknown"]) names.delete(w); // accounts that are also words in this code and text
const files = execFileSync("git", ["ls-files", "--cached", "--others", "--exclude-standard"], { cwd: ROOT }).toString().trim().split("\n").filter((f) => fs.statSync(ROOT + f, { throwIfNoEntry: false })?.isFile() && !/\.(ttf|woff|png|gif|jpg)$/.test(f)), hits = [];
for (const f of files) {
  const text = (f.endsWith(".pdf") ? execFileSync("pdftotext", [ROOT + f, "-"]).toString() : read(f)).replaceAll(/[a-z]+\/(?=vscodesweeper|sweeper-sandbox)/g, "").toLowerCase();
  for (const w of new Set(text.match(/[a-z\d][a-z\d-]{2,}/g) ?? [])) if (names.has(w)) hits.push(`${f}: ${w}`);
}
say(names.size > 50 && !hits.length, `${names.size} account names from the ledger, none in ${files.length} files` + (hits.length ? ": " + hits.join("; ") : ""));
say(!files.some((f) => fs.statSync(ROOT + f).size > 3e6 || /index-.*\.json|records\//.test(f)), "no copy of the source data is in the repository");
process.exit(bad ? 1 : 0);
