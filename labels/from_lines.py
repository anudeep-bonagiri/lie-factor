"""Puts the lines the readers pasted into labels/second_reader.csv. Run: python labels/from_lines.py lines.txt"""
import csv, pathlib, re, sys
sheet = pathlib.Path(__file__).with_name("second_reader.csv"); rows = list(csv.DictReader(sheet.open(newline="", encoding="utf-8-sig")))
seen = {}
for line in open(sys.argv[1]):
    m = re.search(r"SET ([1-5]) \| ((?:\d+:[1-5] ?){20})", line)
    if not m: continue
    for case, answer in (p.split(":") for p in m[2].split()):
        if seen.get(case, answer) != answer: sys.exit(f"Two readers gave case {case} different answers. Keep both and decide how to count them before looking at any result.")
        seen[case] = answer
for r in rows: r["answer"] = seen.get(r["case"], r["answer"])
with sheet.open("w", newline="") as f: w = csv.DictWriter(f, rows[0]); w.writeheader(); w.writerows(rows)
print(sum(bool(r["answer"]) for r in rows), "of 100 filled")
