// The calibration part counted a second time, from the equations in the paper and not from analysis/calibration.py.  node checks/recount_calibration.mjs
import { execFileSync } from "node:child_process";
import fs from "node:fs";
const ROOT = new URL("..", import.meta.url).pathname, LEDGER = "29d967627fb8d871b7ca617ccf9af3a0933511ad", read = (f) => JSON.parse(fs.readFileSync(`${ROOT}results/${f}.json`));
const T = read("calibration"), git = (args, input) => execFileSync("git", args, { cwd: ROOT + ".raw/ledger", input, maxBuffer: 2 ** 31 - 1 });
function records(repo) {
  const ids = git(["ls-tree", "-r", "--format=%(objectname) %(path)", LEDGER, `records/${repo}/items/`]).toString().trim().split("\n").filter((l) => l.endsWith(".md")).map((l) => l.split(" ")[0]);
  const all = git(["cat-file", "--batch"], ids.join("\n") + "\n"), rows = [];
  for (let at = 0; at < all.length;) {
    const nl = all.indexOf(10, at), size = Number(all.subarray(at, nl).toString().split(" ")[2]), head = all.subarray(nl + 1, nl + 1 + size).toString(), r = { repo };
    at = nl + 2 + size;
    for (const [, k, v] of head.slice(4, head.indexOf("\n---\n", 3)).matchAll(/^([A-Za-z]\w*):[ ]?(.*)$/gm)) { const x = v[0] === '"' ? JSON.parse(v) : v.trim(); if (x !== "" && x !== "none") r[k] = x; }
    rows.push(r);
  }
  return rows;
}
const why = (r) => r.closeReason ? ({ duplicate: "duplicate", "implemented-on-main": "fixed" }[r.closeReason] ?? "judgement") : r.proposedLabel ? (/^\*?duplicate$/.test(r.proposedLabel) ? "duplicate" : "judgement") : r.fixedSha ? "fixed" : null;
const decided = (r) => r.triageAction === "propose-close" && why(r) && (r.currentState === "closed" ? r.closerRole === "team" && !r.autoClosedAt : r.dismissedAt);
const posted = (r) => /^(verbatim|embedded|edited)$/.test(r.proposedCommentUsed ?? ""), dup = (r) => r.stateReason === "duplicate" || (r.closedLabels ?? "").split(", ").includes("*duplicate");
const undone = (r) => (r.dismissedAt && r.dismissedKind !== "already-handled") || r.closeVerdict === "wrong" || r.priorCloseVerdict === "wrong" || r.currentState !== "closed";
const match = (r) => why(r) === "duplicate" ? dup(r) : why(r) === "fixed" ? r.stateReason === "completed" : r.stateReason === "not_planned" && !dup(r);
const yes = (r) => +(!undone(r) && (posted(r) || match(r))), said = (r) => +r.confidence, when = (r) => r.closedAt ?? r.dismissedAt, mean = (a) => a.reduce((x, y) => x + y, 0) / a.length;
const idle = (r) => r.stateReason === "completed" && !posted(r) && why(r) !== "fixed" && !undone(r) && !r.closedByPr && !r.closedByCommit;

let bad = 0, checked = 0;
const same = (what, mine, his) => { checked++; if (!(Math.abs(mine - his) < 1e-9)) { bad++; console.log("DIFFERENT", what, mine, his); } };
const code = records("microsoft/vscode"), first = code.filter(decided), start = code.filter((r) => r.triageAction === "propose-close" && r.autoClosedAt).map((r) => r.autoClosedAt).sort()[0];
const second = ["monaco-editor", "vscode-eslint", "vscode-languageserver-node", "vscode-livepreview", "vscode-pull-request-github", "vscode-python-environments", "vscode-python", "vscode-remote-release"].flatMap((r) => records("microsoft/" + r)).filter(decided);
const sets = { first, clear: first.filter((r) => !idle(r)), before: first.filter((r) => when(r) < start), after: first.filter((r) => when(r) >= start), second };

for (const [name, x] of Object.entries(sets)) {
  const S = T.sets[name], base = mean(x.map(yes));
  same(name + " cases", x.length, S.cases); same(name + " stated", mean(x.map(said)), S.stated); same(name + " accepted", base, S.accepted);
  let e = 0; // equation 2, one bin at a time: from (k-1)/15, not included, to k/15, included. Whole hundredths, so no rounding.
  for (let k = 1; k <= 15; k++) { const b = x.filter((r) => { const h = Math.round(said(r) * 100) * 15; return h > (k - 1) * 100 && h <= k * 100; }); if (b.length) e += b.length / x.length * Math.abs(mean(b.map(yes)) - mean(b.map(said))); }
  same(name + " calibration error", e, S.ece);
  const score = mean(x.map((r) => (said(r) - yes(r)) ** 2)), by = Object.values(Object.groupBy(x, (r) => r.confidence));
  same(name + " Brier", score, S.brier); same(name + " skill", 1 - score / (base * (1 - base)), S.skill);
  const rel = by.reduce((t, g) => t + g.length * (said(g[0]) - mean(g.map(yes))) ** 2, 0) / x.length, res = by.reduce((t, g) => t + g.length * (mean(g.map(yes)) - base) ** 2, 0) / x.length;
  same(name + " reliability", rel, S.reliability); same(name + " resolution", res, S.resolution); same(name + " the parts add up", rel - res + base * (1 - base), S.brier);
  for (const b of T.bars[name]) { const h = x.filter((r) => Math.round(said(r) * 100) >= Math.round(b.bar * 100)); same(`${name} bar ${b.bar}`, h.length, b.n); if (h.length) same(`${name} bar ${b.bar} accepted`, mean(h.map(yes)), b.rate); }
  // Groups of cases about the same issue, found by walking from case to case.
  const ends = x.map((r) => [r.closedDuplicateOf && `${r.closedDuplicateOfRepo ?? r.repo}#${r.closedDuplicateOf.replace(/.*#/, "")}`, r.verifyCanonical && `${r.verifyCanonicalRepo ?? r.repo}#${r.verifyCanonical.replace(/.*#/, "")}`, r.fixedSha && "fix " + r.fixedSha.slice(0, 10), `${r.repo}#${r.number}`].filter(Boolean));
  const at = new Map(); ends.forEach((list, i) => list.forEach((k) => at.set(k, [...(at.get(k) ?? []), i])));
  const seen = new Set(); let count = 0, largest = 0, shared = 0;
  for (let i = 0; i < x.length; i++) { if (seen.has(i)) continue; const todo = [i]; let n = 0; seen.add(i); while (todo.length) { const j = todo.pop(); n++; for (const k of ends[j]) for (const m of at.get(k)) if (!seen.has(m)) { seen.add(m); todo.push(m); } } count++; largest = Math.max(largest, n); if (n > 1) shared += n; }
  same(name + " groups", count, T.groups[name].groups); same(name + " largest group", largest, T.groups[name].largest); same(name + " in shared groups", shared, T.groups[name].in_shared);
}
// Each month forecast by the share accepted before it.
const months = [...new Set(first.map((r) => when(r).slice(0, 7)))].sort(), F = T.forward, ahead = first.filter((r) => when(r).slice(0, 7) >= F.first);
same("forecast cases", ahead.length, F.cases); same("forecast by the stated number", mean(ahead.map((r) => (said(r) - yes(r)) ** 2)), F.stated);
same("forecast by the past share", mean(ahead.map((r) => (mean(first.filter((q) => when(q).slice(0, 7) < when(r).slice(0, 7)).map(yes)) - yes(r)) ** 2)), F.past_rate);
for (const m of months) { const h = first.filter((r) => when(r).startsWith(m) && said(r) >= .9), t = T.months[m].now; if (t) { same(m + " over the bar", h.length, t.n); same(m + " accepted", mean(h.map(yes)), t.rate); } }
// The exact limit and the number of checks, by adding up the binomial instead of calling a library.
const logC = (n, k) => { let s = 0; for (let i = 1; i <= k; i++) s += Math.log(n - k + i) - Math.log(i); return s; }, tail = (n, k, p) => { let s = 0; for (let i = k; i <= n; i++) s += Math.exp(logC(n, i) + i * Math.log(p) + (n - i) * Math.log(1 - p)); return s; };
const lower = (k, n) => { let a = 0, b = 1; for (let i = 0; i < 60; i++) { const m = (a + b) / 2; if (tail(n, k, m) < .05) a = m; else b = m; } return a; };
for (const [k, v] of Object.entries(T.checks)) { const n = v.n, ok = Math.round(v.rate * n); if (Math.abs(lower(ok, n) - v.low) > 1e-6) { bad++; console.log("DIFFERENT limit", k); } checked++; }
// Is that many checks enough 8 times in 10, and one fewer not?  Walk the binomial at the target to find the count that settles it, then ask how often the real share gets there.
const point = (n, p) => { const a = [n * Math.log(1 - p)]; for (let k = 1; k <= n; k++) a.push(a[k - 1] + Math.log(n - k + 1) - Math.log(k) + Math.log(p) - Math.log(1 - p)); return a.map(Math.exp); };
const often = (n, p, t = .9) => { const at = point(n, t), real = point(n, p); let s = 0, got = 0; if (p > t) { for (let k = n; k >= 0 && (s += at[k]) <= .05; k--) got += real[k]; } else for (let k = 0; k <= n && (s += at[k]) < .05; k++) got += real[k]; return got; };
for (const [k, v] of Object.entries(T.checks)) if (v.to_settle < 5000) { checked += 2; if (!(often(v.to_settle, v.rate) >= .8 && often(v.to_settle - 1, v.rate) < .8)) { bad++; console.log("DIFFERENT number of checks", k, v.to_settle); } }
for (const [t, n] of Object.entries(T.in_a_row)) same(`${n} in a row for ${t}`, Math.ceil(Math.log(.05) / Math.log(parseFloat(t) / 100)), n);

fs.writeFileSync(`${ROOT}results/calibration.recount.json`, JSON.stringify({ checked, different: bad }, null, 1) + "\n");
console.log({ set: "calibration", checked, different: bad }); process.exit(bad ? 1 : 0);
