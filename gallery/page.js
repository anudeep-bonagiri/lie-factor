import { ring } from "./marks.js";
const $ = (s) => document.querySelector(s), slip = $("#slip"), mark = $("#mark"), still = matchMedia("(prefers-reduced-motion: reduce)").matches;
const holder = mark.querySelector("[data-sheet]"), spot = holder.spots.reduce((a, b) => (Math.hypot(b[0] - 100, b[1] - 110) < Math.hypot(a[0] - 100, a[1] - 110) ? b : a)); // the cross nearest the middle
holder.firstChild.insertAdjacentHTML("beforeend", `<path class="ring" d="${ring(spot, 12)}"/>`);

let wait;
$("#show").addEventListener("click", () => { mark.classList.add("on"); clearTimeout(wait); wait = setTimeout(() => slip.open || slip.showModal(), still ? 0 : 650); });
$("#shut").addEventListener("click", () => slip.close());
$("#next").addEventListener("click", () => { slip.close(); $("#moved").scrollIntoView({ behavior: still ? "auto" : "smooth" }); });
slip.addEventListener("click", (e) => { if (e.target === slip) slip.close(); });
slip.addEventListener("close", () => { mark.classList.remove("on"); $("#show").focus({ preventScroll: true }); });

const months = [["Jul", 40], ["Aug", 53], ["Sep", 77], ["Oct", 88], ["Nov", 93], ["Dec", 93]];
$("#bars").innerHTML = months.map(([m, v]) => `<div><b>${v}%</b><i style="height:${v * .78}%"></i>${m}</div>`).join("");
