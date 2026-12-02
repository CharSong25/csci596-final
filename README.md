# How Often Should We Save an MD Trajectory?

**Evaluating trajectory sampling accuracy and data cost in molecular dynamics visualization**

**Char Song — CSCI 596, Fall 2026**

This project extends the **kinetic-energy coloring idea in Assignment 7** with a quantitative question:

> How much kinetic-energy information do we lose when saving fewer MD snapshots, and how much data can we save?

**Stage:** preliminary project for the December 2 presentation. Professor Nakano approved the topic on November 18. A reproducible baseline and a small global-temperature pilot are available; the full per-atom analysis and VMD comparison animation are planned.

## Problem

Dense trajectory output preserves rapid changes but produces more data. Coarse output may preserve an average while missing short-lived peaks. I will measure these effects rather than judge sampling quality only by animation smoothness.

## Method

1. Use the course Lennard-Jones MD code to record a dense reference trajectory, including positions, velocities, atom IDs, and simulation time.
2. Keep the **integration timestep fixed** and subsample the **same trajectory** every **1, 5, 10, 25, 50, or 100 steps**.
3. Compare **kinetic-energy time-series error, missed per-atom peaks, mean deviations, and file size**. Check starting offsets and random seeds.
4. Use **VMD kinetic-energy coloring**, with identical camera, simulation-time range, and color scale, to illustrate the differences.

The initial system is 108 atoms for debugging and approximately 256 atoms for the main study. Sampling changes the saved data, not the simulated dynamics.

## Expected Results

- Tables and plots of **accuracy versus data size**.
- Evidence about whether means and peaks require different sampling densities.
- A short VMD comparison animation and a reproducible methods/results report.

These are planned outputs; no universal best interval or performance improvement is assumed.

## Current Progress: Reproducible Pilot

The original course C program has been compiled and run locally. This pilot subsamples its **global-temperature output** over reduced time **5–25**, from the same reference record. It is **not yet the per-atom kinetic-energy experiment**.

| Output interval (steps) | Samples | Mean deviation | Missed temperature peak |
| --- | ---: | ---: | ---: |
| 1 (reference) | 4001 | 0.000% | 0.000% |
| 10 | 401 | 0.011% | 0.356% |
| 100 | 41 | 0.214% | 4.988% |

This example motivates the question: **a small mean deviation can coexist with a larger missed peak**. One seed and rounded stdout do not establish equilibration, per-atom accuracy, or a general sampling rule. Actual trajectory bytes remain a planned measurement; sample count alone is not storage cost.

**Next:** export per-atom velocities and energies, validate the metrics, compare seeds and offsets, and build the VMD visualization.

## Reproduce the Pilot

From the repository root, using Python 3.9 or later (standard library only):

```bash
python scripts/analyze_pilot.py
python -m unittest discover -s tests -v
```

This analyzes the included [recorded output](examples/pilot/108_atoms_stdout.txt) and writes [JSON](results/pilot_metrics.json) and [CSV](results/pilot_metrics.csv). This small pilot needs no GPU, cluster login, VMD, or plotting package.

Generate fresh output on Windows with MSVC Build Tools installed:

```powershell
./scripts/run_baseline.ps1
python scripts/analyze_pilot.py --input results/baseline_stdout.txt --output-dir results/fresh_pilot
```

Or on Linux/macOS with a C compiler:

```bash
mkdir -p build
cc -O2 src/baseline/md.c -o build/md_baseline -lm
./build/md_baseline < examples/pilot/md.in > results/baseline_stdout.txt
python scripts/analyze_pilot.py --input results/baseline_stdout.txt --output-dir results/fresh_pilot
```

Fresh output may differ in its last digits across compilers. The included record is from November 18, 2026. Its analysis window is exploratory, not proof of equilibrium.

## Repository Guide

| Location | Contents |
| --- | --- |
| `src/baseline/` | Unmodified course MD source and header |
| `examples/pilot/` | Recorded input, stdout, and provenance |
| `scripts/` | Pilot analysis and baseline build/run script |
| `tests/` | Small known-answer checks |
| `results/` | Recomputed pilot metrics |
| `Doc/` | Plans, requirements, and presentation notes |

See [sources and attribution](SOURCES.md), the [English plan](Doc/Final_Project_Plan_English.docx), and [one-minute presentation notes](Doc/PRESENTATION_NOTES.md).
