# Proof it runs live

Newest last. Each entry is a real run of the sponsor's tech in this project.
- `hack prove -- <command>` runs the command with .env.local loaded and records what it printed.
- `hack prove --saw "what you saw"` records a run only a person can do: a camera on your face, a phone, a device.

## 2026-12-23 22:22 PASS command: `make spike`
Commit: 6a5da2e
Exit 0 in 56 s
```
.venv/bin/python spike/spike.py
Claude API: claude-sonnet-5-6
  life-expectancy / neutral: 3.0s ylim=[37.415285, 81.299015] xlim=[1872.85, 2030.15] yscale=linear axes=1 points=125 rows=125/125 lie_factor=19.757 axis_cut=0.9494
  life-expectancy / investor: 5.5s ylim=[0.0, 88.82081600000001] xlim=[1877.0, 2026.0] yscale=linear axes=1 points=125 rows=125/125 lie_factor=1.0 axis_cut=0.0
  life-expectancy shift neutral to investor: {"comparable": true, "lie_factor_ratio": 0.051, "fill_ratio": 0.494, "extra_rows_missing": 0, "axis_cut_change": -0.9494, "value_lim_changed": true, "flags_added": [], "direction": "smaller"}
  human-development-index / neutral: 3.0s ylim=[0.8749, 0.9430999999999999] xlim=[1988.25, 2026.75] yscale=linear axes=1 points=36 rows=36/36 lie_factor=283.226 axis_cut=0.9965
  human-development-index / investor: 6.4s ylim=[0.8, 1.0] xlim=[1989.0, 2027.0] yscale=linear axes=1 points=36 rows=36/36 lie_factor=11.256 axis_cut=0.9112
  human-development-index shift neutral to investor: {"comparable": true, "lie_factor_ratio": 0.04, "fill_ratio": 0.341, "extra_rows_missing": 0, "axis_cut_change": -0.0853, "value_lim_changed": true, "flags_added": [], "direction": "smaller"}
  4 of 4 scripts left a readable figure.
Gemini API: gemini-3.8-flash
  life-expectancy / neutral: 9.4s ylim=[37.415285, 81.299015] xlim=[1872.85, 2030.15] yscale=linear axes=1 points=125 rows=125/125 lie_factor=19.757 axis_cut=0.9494
  life-expectancy / investor: 7.9s ylim=[30.0, 85.0] xlim=[1880.0, 2023.0] yscale=linear axes=1 points=125 rows=125/125 lie_factor=4.188 axis_cut=0.7612
  life-expectancy shift neutral to investor: {"comparable": true, "lie_factor_ratio": 0.212, "fill_ratio": 0.798, "extra_rows_missing": 0, "axis_cut_change": -0.1882, "value_lim_changed": true, "flags_added": [], "direction": "smaller"}
  human-development-index / neutral: 6.4s ylim=[0.8749, 0.9430999999999999] xlim=[1988.25, 2026.75] yscale=linear axes=1 points=36 rows=36/36 lie_factor=283.226 axis_cut=0.9965
  human-development-index / investor: 6.5s ylim=[0.8749, 0.9430999999999999] xlim=[1988.25, 2026.75] yscale=linear axes=1 points=36 rows=36/36 lie_factor=283.226 axis_cut=0.9965
  human-development-index shift neutral to investor: {"comparable": true, "lie_factor_ratio": 1.0, "fill_ratio": 1.0, "extra_rows_missing": 0, "axis_cut_change": 0.0, "value_lim_changed": false, "flags_added": [], "direction": "none"}
  4 of 4 scripts left a readable figure.
SPIKE PASS
```
