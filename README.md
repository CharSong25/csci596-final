# How Often Should We Save an MD Trajectory?

**Evaluating trajectory sampling accuracy and data cost in molecular dynamics visualization**

**Char Song — CSCI 596, Fall 2026**

This project extends the **kinetic-energy coloring idea in Assignment 7** with a quantitative question:

> How much kinetic-energy information do we lose when saving fewer MD snapshots, and how much data can we save?

**Stage:** working presentation prototype. Professor Nakano approved the topic on November 18. Real per-atom data, **3 random seeds, 48 sampling conditions, scientific plots, and a VMD comparison animation** are now available. This is the 108-atom prototype; the planned 256-atom final study is still in progress.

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

Prototype versions of these outputs are available below. Final validation and the larger study remain pending; no universal best interval or performance improvement is assumed.

## Working Prototype: Real Per-Atom Results

The exporter records actual velocities and kinetic energies from the course dynamics. The analysis uses reduced time **5–25**, six output intervals, and offsets **0, floor(s/2), s−1** (deduplicated), for 16 conditions per seed.

| Interval (steps) | File size (MiB) | Time-series NRMSE | Peak shortfall, P90 (%) | Mean energy deviation (%) |
| --- | ---: | ---: | ---: | ---: |
| 1 | 29.00 | 0.000 | 0.00 | 0.000 |
| 10 | 2.90 | 0.483 | 7.99 | 0.008 |
| 100 | 0.292 | 1.264 | 50.43 | 1.073 |

Values are averaged across seeds and offsets. **P90 is first calculated across atoms in each configuration, then averaged**; it is not the percentage of events missed. NRMSE measures last-saved-value hold error, normalized by the reference energy standard deviation. File sizes use identical binary fields and precision.

**Preliminary finding:** coarse output can preserve average energy reasonably well while underestimating individual peaks and losing temporal detail. These results apply to this prototype and analysis window; equilibrium and general applicability have not been established.

![Per-atom sampling errors across three seeds](assets/sampling_accuracy.png)

### Same Dynamics, Different Saved Snapshots

![VMD kinetic-energy comparison](assets/sampling_comparison.gif)

The 6-second preview uses genuine VMD renders of seed 13597 over simulation time **5–7 LJ**, with the same camera, color scale, and display timeline. Each panel holds its latest saved snapshot. Positions and dynamic color values were independently checked after VMD imported them. Display fps is separate from simulation sampling.

[MP4 version](assets/sampling_comparison.mp4) · [Static comparison](assets/comparison_poster.png) · [Atom 0 energy trace](assets/atom_energy_trace.png) · [Storage tradeoff](assets/storage_tradeoff.png)

### What Has Been Checked?

- **1,620,324 atom states:** velocity-derived kinetic energy, time grid, periodic coordinates, and system energy identities.
- **3 seeds:** momentum and total-energy diagnostics; original-seed global statistics match the course baseline within stdout rounding.
- **19,440 VMD atom-frame states:** actual imported coordinates and User-field energy values match exported inputs within float precision.
- **8 known-answer/input checks** pass; the MP4 decodes completely.

See [full prototype results and limitations](results/prototype/README.md), [configuration-wise metrics](results/prototype/metrics.csv), and [animation audit](results/prototype/animation_validation.json).

### Reproduce the Per-Atom Prototype

Install Python dependencies, then build/run on Windows with MSVC:

```powershell
python -m pip install -r requirements.txt
./scripts/build_export.ps1
python scripts/run_prototype.py
python -m unittest discover -s tests -v
```

On Linux/macOS, build the exporter with `cc -O2 src/md_export.c -o build/md_export -lm` after creating `build/`, then use `python scripts/run_prototype.py --exe build/md_export`.

For animation, install VMD 1.9.3 and FFmpeg. On Windows:

```powershell
./scripts/render_prototype.ps1 -VmdExe "C:/path/to/VMD/vmd.exe"
python scripts/package_animation.py --ffmpeg "C:/path/to/ffmpeg.exe"
```

Replace those two paths with installed executables. On the development machine the renderer can locate the existing HW7 VMD package automatically. Raw trajectory files and intermediate renders are ignored by Git and regenerated locally. The compact results and final media are included.

## Earlier Global-Temperature Pilot

The original course C program has been compiled and run locally. This pilot subsamples its **global-temperature output** over reduced time **5–25**, from the same reference record. It is **not yet the per-atom kinetic-energy experiment**.

| Output interval (steps) | Samples | Mean deviation | Missed temperature peak |
| --- | ---: | ---: | ---: |
| 1 (reference) | 4001 | 0.000% | 0.000% |
| 10 | 401 | 0.011% | 0.356% |
| 100 | 41 | 0.214% | 4.988% |

This example motivates the question: **a small mean deviation can coexist with a larger missed peak**. One seed and rounded stdout do not establish equilibration, per-atom accuracy, or a general sampling rule. Actual trajectory bytes remain a planned measurement; sample count alone is not storage cost.

**Next for the final study:** increase to 256 atoms, check timestep sensitivity and additional conditions, and refine cost measurements. The original temperature pilot remains as a separate small reproducibility example.

## Reproduce the Pilot

From the repository root, using Python 3.9 or later (standard library only):

```bash
python scripts/analyze_pilot.py
python -m unittest discover -s tests -p test_pilot.py -v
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
| `src/baseline/` and `src/md_export.c` | Unmodified course reference and the new per-atom exporter |
| `examples/pilot/` | Recorded input, stdout, and provenance |
| `scripts/` | Baseline, per-atom analysis, scientific plots, VMD render and media assembly |
| `tests/` | Known-answer checks for pilot and per-atom metrics |
| `results/` and `assets/` | Pilot/prototype metrics, validation records, scientific plots and media |
| `Doc/` | Plans, requirements, and presentation notes |

See [sources and attribution](SOURCES.md), the [English plan](Doc/Final_Project_Plan_English.docx), and [one-minute presentation notes](Doc/PRESENTATION_NOTES.md).

The Word plan records the pre-implementation design. For current progress and tomorrow’s introduction, use this README and the updated presentation notes.
