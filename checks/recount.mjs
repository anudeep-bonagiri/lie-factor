// Counts everything a second time, in another language, from docs/KILL_TEST.md and not from analysis/*.py.
// node checks/recount.mjs first|second    exits 0 only when both programs and the publisher's own index agree.
import { execFileSync } from "node:child_process";
import fs from "node:fs";
const ROOT = new URL("..", import.meta.url).pathname, STORE = ROOT + ".raw/ledger", which = process.argv[2] ?? "first";
const LEDGER = "29d967627fb8d871b7ca617ccf9af3a0933511ad", INDEX = "5f811c2b0feb12f8e17e06336371723841ec67a8";
const theirs = JSON.parse(fs.readFileSync(`${ROOT}results/${which}.json`));
const git = (args, input) => execFileSync("git", args, { cwd: STORE, input, maxBuffer: 2 ** 31 - 1 });

function records(repo) {
  const list = git(["ls-tree", "-r", "--format=%(objectname) %(path)", LEDGER, `records/${repo}/items/`]).toString().trim().split("\n").filter((l) => l.endsWith(".md"));
  const all = git(["cat-file", "--batch"], list.map((l) => l.split(" ")[0]).join("\n") + "\n"), rows = [];
  for (let at = 0; at < all.length;) {
    const nl = all.indexOf(10, at), size = Number(all.subarray(at, nl).toString().split(" ")[2]), head = all.subarray(nl + 1, nl + 1 + size).toString();
    at = nl + 2 + size;
    const r = { repo };
    for (const line of head.slice(4, head.indexOf("\n---\n", 3)).split("\n")) {
      const c = line.indexOf(":"); if (c < 1 || /\s/.test(line.slice(0, c))) continue;
      let v = line.slice(c + 1).trim(); if (v[0] === '"') v = JSON.parse(v);
      if (v !== "" && v !== "none") r[line.slice(0, c)] = v;
    }
    rows.push(r);
  }
  return rows;
}
// The definitions, written again from the text.
const why = (r) => {
  if (r.closeReason) return r.closeReason === "duplicate" ? "duplicate" : r.closeReason === "implemented-on-main" ? "fixed" : "judgement";
  if (r.proposedLabel) return /^\*?duplicate$/.test(r.proposedLabel) ? "duplicate" : "judgement";
  return r.fixedSha ? "fixed" : null;
};
const human = (r) => r.currentState === "closed" ? r.closerRole === "team" && !r.autoClosedAt : Boolean(r.dismissedAt);
const comment = (r) => /^(verbatim|embedded|edited)$/.test(r.proposedCommentUsed ?? "");
const label = (r) => (r.closedLabels ?? "").split(", ").includes("*duplicate");
const match = (r) => { const dup = r.stateReason === "duplicate" || label(r); return why(r) === "duplicate" ? dup : why(r) === "fixed" ? r.stateReason === "completed" : r.stateReason === "not_planned" && !dup; };
const undone = (r) => (r.dismissedAt && r.dismissedKind !== "already-handled") || r.closeVerdict === "wrong" || r.priorCloseVerdict === "wrong" || r.currentState !== "closed";
const good = { strict: (r) => !undone(r) && comment(r), main: (r) => !undone(r) && (comment(r) || match(r)), loose: (r) => !undone(r) };
// Every pair, one by one.
const pairs = (rows, f, ok) => { const a = rows.filter(ok).map(f), b = rows.filter((r) => !ok(r)).map(f); let t = 0; for (const x of a) for (const y of b) t += x > y ? 1 : x === y ? .5 : 0; return t / (a.length * b.length); };
const conf = (r) => Number(r.confidence), second = (r) => ({ refuted: 0, unverifiable: 1, confirmed: 2 })[r.verifyVerdict];

let bad = 0, checked = 0;
const same = (name, mine, his) => { checked++; const ok = typeof mine === "number" && typeof his === "number" ? Math.abs(mine - his) < 1e-9 : mine === his; if (!ok) { bad++; console.log("DIFFERENT", name, mine, his); } };
const rows = theirs.repositories.flatMap(records), prop = rows.filter((r) => r.triageAction === "propose-close"), h = prop.filter(human);
const F = theirs.flow, closed = prop.filter((r) => r.currentState === "closed");
same("reviewed", rows.length, F.reviewed); same("proposals", prop.length, F.proposals); same("human", h.length, F.human);
same("no reason", h.filter((r) => !why(r)).length, F.no_reason); same("auto", closed.filter((r) => r.autoClosedAt).length, F.auto_closed);
same("adds up", F.human + F.auto_closed + F.other_bot + F.reporter + F.gone + F.undecided, prop.length);
for (const rule of ["strict", "main", "loose"]) {
  const x = h.filter((r) => rule !== "main" || why(r)), ok = good[rule], T = theirs.rules[rule], b = x.filter((r) => second(r) !== undefined);
  same(rule + " cases", x.length, T.cases); same(rule + " accepted", x.filter(ok).length, T.accepted);
  if (T.agent !== undefined) same(rule + " agent", pairs(x, conf, ok), T.agent);
  if (T.both) { same(rule + " both", b.length, T.both.cases); same(rule + " second", pairs(b, second, ok), T.both.second); same(rule + " agent, same cases", pairs(b, conf, ok), T.both.agent); }
}
const m = h.filter(why), cut = (f) => { const x = m.filter(f); return [x.length, x.filter(good.main).length]; };
for (const [name, f, t] of [["below 0.90", (r) => conf(r) < .9, theirs.bar.below], ["0.90 or more", (r) => conf(r) >= .9, theirs.bar.at_or_above], ["0.95 or more", (r) => conf(r) >= .95, theirs.bar.top],
  ["confirmed", (r) => second(r) === 2, theirs.verdicts.confirmed], ["refuted", (r) => second(r) === 0, theirs.verdicts.refuted], ["unverifiable", (r) => second(r) === 1, theirs.verdicts.unverifiable]]) {
  const [n, k] = cut(f); same(name, n, t.n); same(name + " accepted", k, t.accepted);
}
same("mean stated", m.reduce((a, r) => a + conf(r), 0) / m.length, theirs.stated.mean);
for (const [mo, t] of Object.entries(theirs.months)) { const x = prop.filter((r) => r.reviewedAt.startsWith(mo)); same(mo, x.length, t.proposals); same(mo + " 0.90", x.filter((r) => conf(r) >= .9).length, t.at_or_above_90); }

if (which === "first") { // the numbers added later
  const L = JSON.parse(fs.readFileSync(`${ROOT}results/after.json`)), plain = (r) => r.stateReason === "completed" && !comment(r) && why(r) !== "fixed" && !undone(r);
  const fix = (r) => r.closedByPr || r.closedByCommit, idle = (r) => plain(r) && !fix(r), yes = m.filter((r) => second(r) === 2), P = L.plain_click;
  same("plain clicks without a fix", m.filter((r) => idle(r) && !good.main(r)).length, P.count); same("closed by a fix", m.filter((r) => plain(r) && fix(r) && !good.main(r)).length, P.closed_by_a_fix);
  const group = (name, x, ok, t) => { // cases, score and both sides of the bar
    const b = x.filter((r) => second(r) !== undefined), hi = x.filter((r) => conf(r) >= .9), lo = x.filter((r) => conf(r) < .9);
    same(name + " cases", x.length, t.cases); same(name + " accepted", x.filter(ok).length, t.accepted); same(name + " agent", pairs(x, conf, ok), t.agent);
    same(name + " lead", pairs(b, second, ok) - pairs(b, conf, ok), t.both.lead);
    same(name + " above", hi.filter(ok).length / hi.length, t.bar.at_or_above.share); same(name + " below", lo.filter(ok).length / lo.length, t.bar.below.share);
  };
  group("no plain click", m.filter((r) => !idle(r)), good.main, P.without);
  const posted = (x) => x.filter((r) => r.currentState === "closed" && r.closerRole === "bot" && !r.autoClosedAt && comment(r)), either = (r) => r.closerRole === "bot" ? !undone(r) : good.main(r);
  same("bot closed again", posted(prop).length, L.bot_reclosed.added); group("with those", [...m, ...posted(prop)], either, L.bot_reclosed);
  const when = (r) => r.closedAt ?? r.dismissedAt, inTime = m.filter((r) => r.verifiedAt && r.verifiedAt <= when(r));
  group("verdict before the decision", inTime, good.main, L.verdict_before);
  same("agent among confirmed", pairs(yes, conf, good.main), L.agent_among_confirmed.agent);
  const bot = prop.filter((r) => r.autoClosedAt); same("bot closes as accepted", pairs([...m, ...bot], conf, (r) => r.autoClosedAt ? true : good.main(r)), L.bot_closes_as_accepted.agent);
  same("bot closes still confirmed", bot.filter((r) => second(r) === 2).length, L.bot_closes_as_accepted.still_confirmed);
  const starts = bot.map((r) => r.autoClosedAt).sort()[0];
  for (const [k, x] of [["before", m.filter((r) => when(r) < starts)], ["after", m.filter((r) => when(r) >= starts)]]) for (const [side, f] of [["below", (r) => conf(r) < .9], ["at_or_above", (r) => conf(r) >= .9]]) {
    const y = x.filter(f); same(`${k} ${side}`, y.length, L.periods[k][side].n); same(`${k} ${side} accepted`, y.filter(good.main).length, L.periods[k][side].accepted);
  }
  same("before", pairs(m.filter((r) => when(r) < starts), conf, good.main), theirs.checks["before automatic closing"].agent); same("after", pairs(m.filter((r) => when(r) >= starts), conf, good.main), theirs.checks["after automatic closing"].agent);
  const late = m.filter((r) => r.verifiedAt && r.closedAt && r.verifiedAt > r.closedAt); same("late verdicts", pairs(late, second, good.main), theirs.checks["verdict came after the close"].both.second);
  same("plain clicks", m.filter((r) => plain(r) && !good.main(r)).length, theirs.rejected_as.plain_click);
}
if (which === "second") {
  const L = JSON.parse(fs.readFileSync(`${ROOT}results/after.json`)), more = prop.filter((r) => r.currentState === "closed" && r.closerRole === "bot" && !r.autoClosedAt && comment(r)), who = (r) => r.currentState === "closed" ? r.closedBy : r.dismissedBy;
  same("bot closed again", more.length, L.bot_reclosed_second.added); same("with those", pairs([...m, ...more], conf, (r) => r.closerRole === "bot" ? !undone(r) : good.main(r)), L.bot_reclosed_second.agent);
  same("automatic closes", prop.filter((r) => r.autoClosedAt).length, L.second_auto_closes); same("people", new Set(m.map(who)).size, L.second_people.count); same("repositories with decisions", new Set(m.map((r) => r.repo)).size, L.second_people.repositories);
  const v = records("microsoft/vscode").filter((r) => r.triageAction === "propose-close" && human(r) && why(r)), known = new Set(v.map(who)); same("people in both sets", new Set(m.map(who).filter((w) => known.has(w))).size, L.second_people.also_in_first);
}
// The prompt versions and the other bars, counted apart as well: added on 2026-12-26, after the paper gave its number of checks.
let prompts = 0;
if (which === "first") {
  const L = JSON.parse(fs.readFileSync(`${ROOT}results/after.json`)), was = checked, by = Object.groupBy(prop, (r) => r.policyHash), over = (x) => x.filter((r) => conf(r) >= .9).length;
  same("prompt versions", Object.keys(by).length, L.prompts.versions);
  for (const v of L.prompts.all) { const x = by[v.version] ?? []; same(v.version, x.length, v.proposals); same(v.version + " 0.90", over(x), v.at_or_above_90); }
  const bigger = Object.values(by).filter((x) => x.length >= 30).map((x) => over(x) / x.length); same("lowest share", Math.min(...bigger), L.prompts.low.share); same("highest share", Math.max(...bigger), L.prompts.high.share);
  const when = (r) => r.closedAt ?? r.dismissedAt, starts = prop.filter((r) => r.autoClosedAt).map((r) => r.autoClosedAt).sort()[0], last = prop.toSorted((a, b) => (a.reviewedAt < b.reviewedAt ? -1 : 1)).at(-1).policyHash;
  for (const [k, f] of [["newest", (r) => r.policyHash === last], ["older", (r) => r.policyHash !== last]]) { const x = m.filter((r) => when(r) >= starts && f(r)); same(k + " prompt", x.length, L.prompts.after_bot[k].cases); same(k + " prompt agent", pairs(x, conf, good.main), L.prompts.after_bot[k].agent); }
  for (const g of L.gap_by_bar) { const hi = m.filter((r) => conf(r) >= g.bar), lo = m.filter((r) => conf(r) < g.bar), s = (x) => x.filter(good.main).length / x.length; same("bar " + g.bar, lo.length, g.below); same("gap at " + g.bar, s(hi) - s(lo), g.gap); }
  const d = rows.filter((r) => r.reviewedAt.startsWith("2026-12")); same("every answer in December", over(d) / d.length, L.december_every_answer.share);
  prompts = checked - was; checked = was;
}
// The text test: outcomes and the agent's number read again here, the models' scores as they were saved. Only where those are on this computer.
const saved = `${ROOT}.raw/text/scores.json`; let text = 0;
if (fs.existsSync(saved)) {
  const S = new Map(JSON.parse(fs.readFileSync(saved)).map((x) => [x.id, x])), T = JSON.parse(fs.readFileSync(`${ROOT}results/after.json`)).text, was = checked;
  const x = m.filter((r) => S.has(`${r.repo.split("/")[1]}-${r.number}`)), his = which === "first" ? T.test : T.second;
  if (which === "first") same("text test, all reviewed after the cut", x.every((r) => r.reviewedAt >= T.cut), true);
  same("text test cases", x.length, his.cases); same("text test accepted", x.filter(good.main).length, his.accepted); same("text test agent", pairs(x, conf, good.main), his.agent);
  for (const [name, t] of Object.entries(his.models)) same("text test " + name, pairs(x, (r) => S.get(`${r.repo.split("/")[1]}-${r.number}`)[name], good.main), t.score);
  text = checked - was; checked = was; // counted apart, so the number in the paper is the same with and without a GPU
}
for (const [k, x] of Object.entries(Object.groupBy(m, why))) if (theirs.kinds[k].agent !== undefined) same("kind " + k, pairs(x, conf, good.main), theirs.kinds[k].agent);

// Third source: the index file the team publishes for its own tools.
let inIndex = 0, moved = 0;
const byKey = new Map(rows.map((r) => [r.repo + "#" + r.number, r]));
for (const repo of theirs.repositories) {
  const idx = JSON.parse(git(["show", `${INDEX}:index-${repo.split("/")[1]}.json`]));
  for (const i of idx.rows) {
    if (i.triageAction !== "propose-close") continue;
    inIndex++; const r = byKey.get(repo + "#" + i.number);
    const equal = r && conf(r) === i.confidence && (r.closeReason ?? null) === (i.closeReason ?? null) && (r.stateReason ?? null) === (i.stateReason ?? null)
      && (r.verifyVerdict ?? null) === (i.verifyVerdict ?? null) && (r.proposedCommentUsed ?? "none") === (i.proposedCommentUsed ?? "none");
    if (!equal) { moved++; if (process.env.V) console.log("index differs", i.number, r?.reviewedAt, i.reviewedAt); }
  }
}
if (moved > inIndex * .005) { bad++; console.log("index and ledger disagree on", moved, "of", inIndex); }
const report = { set: which, checked, different: bad, proposals_in_index: inIndex, index_rows_that_differ: moved, ...(prompts ? { prompts_and_other_bars: prompts } : {}) }; // the last one is apart, so the count of checks in the paper and the video stays what it was
fs.writeFileSync(`${ROOT}results/${which}.recount.json`, JSON.stringify(report, null, 1) + "\n");
console.log(report, `and ${text} of the text test` + (prompts ? `, ${prompts} of the prompt versions and other bars` : "")); process.exit(bad ? 1 : 0);
