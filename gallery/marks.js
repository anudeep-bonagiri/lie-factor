// Pen dots and red pencil crosses, drawn the same way every time.
const random = (seed) => () => { seed = (seed + 0x6d2b79f5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed); t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const f = (n) => n.toFixed(1);

const dot = (x, y, r, rnd) => { // a pressed pen dot: a small blob, not a circle
  const p = Array.from({ length: 7 }, (_, i) => { const a = (i / 7) * 6.283 + rnd() * .3, d = r * (.82 + rnd() * .34); return [x + Math.cos(a) * d, y + Math.sin(a) * d]; });
  const mid = (a, b) => `${f((a[0] + b[0]) / 2)} ${f((a[1] + b[1]) / 2)}`;
  return `M${mid(p[6], p[0])}` + p.map((q, i) => `Q${f(q[0])} ${f(q[1])} ${mid(q, p[(i + 1) % 7])}`).join("") + "Z";
};
const cross = (x, y, r, rnd) => {
  const j = () => (rnd() - .5) * r * .5, s = r * 1.15;
  return `M${f(x - s + j())} ${f(y - s + j())}Q${f(x + j())} ${f(y + j())} ${f(x + s + j())} ${f(y + s + j())}M${f(x + s + j())} ${f(y - s + j())}Q${f(x + j())} ${f(y + j())} ${f(x - s + j())} ${f(y + s + j())}`;
};

// total marks in rows of `across`, `not` of them crosses, spread out. Returns { svg, spots } with the centre of every cross.
export function sheet({ total = 100, not, across = 10, seed = 1, gap = 20, label }) {
  const rnd = random(seed), order = Array.from({ length: total }, (_, i) => [rnd(), i]).sort((a, b) => a[0] - b[0]).map((v) => v[1]), red = new Set(order.slice(0, not));
  const h = Math.ceil(total / across) * gap, w = across * gap, spots = []; let ink = "", pencil = "";
  for (let i = 0; i < total; i++) {
    const x = (i % across + .5) * gap + (rnd() - .5) * 2.4, y = (Math.floor(i / across) + .5) * gap + (rnd() - .5) * 2.4;
    if (red.has(i)) { pencil += cross(x, y, 4.6, rnd); spots.push([x, y]); } else ink += dot(x, y, 5.2, rnd);
  }
  return { spots, svg: `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${label}"><path class="ink" d="${ink}"/><path class="red" d="${pencil}"/></svg>` };
}

// A loose ring round one mark, as a teacher would draw it.
export const ring = ([x, y], r = 15) => `M${f(x + r * .3)} ${f(y - r * 1.05)}C${f(x - r)} ${f(y - r * 1.25)} ${f(x - r * 1.45)} ${f(y + r * .2)} ${f(x - r * .75)} ${f(y + r * .85)}S${f(x + r * 1.35)} ${f(y + r * .95)} ${f(x + r * 1.2)} ${f(y - r * .15)}S${f(x + r * .1)} ${f(y - r * 1.35)} ${f(x - r * .55)} ${f(y - r * .85)}`;

for (const el of document.querySelectorAll("[data-sheet]")) {
  const [total, not, across, seed] = el.dataset.sheet.split(" ").map(Number), s = sheet({ total, not, across, seed, label: el.dataset.label });
  el.innerHTML = s.svg; el.spots = s.spots;
}
