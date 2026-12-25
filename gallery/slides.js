const slides = [...document.querySelectorAll(".slide")], go = document.querySelector(".go");
const now = () => slides.reduce((a, s, i) => { const d = Math.abs(s.getBoundingClientRect().top + s.offsetHeight / 2 - innerHeight / 2); return d < a[1] ? [i, d] : a; }, [0, 1e9])[0];
const to = (i) => slides[Math.max(0, Math.min(slides.length - 1, i))].scrollIntoView({ block: "center" });
addEventListener("keydown", (e) => {
  const step = { ArrowRight: 1, ArrowDown: 1, PageDown: 1, " ": 1, ArrowLeft: -1, ArrowUp: -1, PageUp: -1 }[e.key];
  if (step && innerWidth >= 700 && !e.target.closest("a,button")) { e.preventDefault(); to(now() + step); }
});
go.children[0].onclick = () => to(now() - 1); go.children[1].onclick = () => to(now() + 1);
let sleep; addEventListener("pointermove", () => { go.classList.add("awake"); clearTimeout(sleep); sleep = setTimeout(() => go.classList.remove("awake"), 1500); });
if (/^#s[1-8]$/.test(location.hash)) addEventListener("load", () => to(Number(location.hash[2]) - 1));
document.querySelector(".bars").innerHTML = [["Jun", 27], ["Jul", 40], ["Aug", 53], ["Sep", 77], ["Oct", 88], ["Nov", 93], ["Dec", 93]].map(([m, v]) => `<div><b>${v}%</b><i style="height:${v * .8}%"></i>${m}</div>`).join("");
