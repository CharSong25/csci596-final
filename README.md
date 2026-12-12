# How Often Should We Save an MD Trajectory?

**Char Song — CSCI 596 Final Project**

How much kinetic-energy information do we lose when we save fewer molecular dynamics snapshots? In the **256-atom Lennard-Jones study**, saving every 100 integration steps at the main timestep reduced trajectory storage by **98.99%** relative to saving every step. The relative error in mean kinetic energy was **0.2882%**, and the P90 of per-atom peak shortfalls averaged **51.33%**.

[Full results and figures](results/final_sampling_tradeoff_v1/full/README.md) · [Metrics CSV](results/final_sampling_tradeoff_v1/full/metrics.csv) · [Reproduce the study](Doc/FINAL_STUDY_PROTOCOL.md#running-the-study) · [VMD animation](#256-atom-vmd-animation)

## Results

| Save every | File size (MiB) | Storage saved | System-wide mean kinetic-energy error | Peak shortfall P90 | Hold RMSE (LJ) | Linear RMSE (LJ) |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1 step | 71.27 | 0.00% | 0.0000% | 0.00% | 0.0000 | 0.0000 |
| 5 steps | 14.26 | 80.00% | 0.0031% | 2.49% | 0.1461 | 0.0280 |
| 10 steps | 7.13 | 90.00% | 0.0093% | 9.08% | 0.2970 | 0.0980 |
| 25 steps | 2.85 | 95.99% | 0.1021% | 26.59% | 0.5576 | 0.3281 |
| 50 steps | 1.43 | 97.99% | 0.2011% | 39.24% | 0.6963 | 0.5078 |
| 100 steps | 0.72 | 98.99% | 0.2882% | 51.33% | 0.7780 | 0.6295 |

Saving every 100 steps gave an average error of **0.2882%** in the system-wide mean. Across the tested seeds and offsets, the median error in individual atoms' time-averaged kinetic energies averaged **7.17%**. [Per-atom mean errors and offset checks](results/final_sampling_tradeoff_v1/full/README.md#supplementary-checks)

![Mean-energy error and per-atom peak shortfall against measured trajectory size](assets/final_sampling_tradeoff_v1/sampling_storage_tradeoff.png)

The table summarizes the main timestep (0.005 in reduced Lennard-Jones units). Each row averages offsets within each seed and then weights the three seeds equally. The mean pools all atoms and recorded times. P90 summarizes per-atom peak shortfalls within each condition before averaging. The shaded areas show the observed range across seeds and offsets.

At the same storage cost, linear interpolation lowered RMSE by **67%** for the 10-step interval and **19%** for the 100-step interval. A peak between saved snapshots can still be missed entirely. [Single-atom example](results/final_sampling_tradeoff_v1/full/README.md#a-peak-between-saved-snapshots)

The strong loss of peak information persisted when the integration timestep was halved and the physical output intervals were held fixed. [Reconstruction and timestep figures](results/final_sampling_tradeoff_v1/full/README.md#figures)

## How the study works

The project extends Assignment 7's kinetic-energy coloring idea. It uses the course Lennard-Jones solver to generate six dense reference trajectories from three seeds and two integration timesteps. It then subsamples each reference offline at matched physical output intervals and offsets, producing **96 sampling conditions**. Both reconstruction methods use the same saved energies, and each condition is scored against its own dense reference over LJ time 5–25. Storage is measured from the actual binary files.

The course code supplies the solver. This project adds per-atom export, sampling schedules, error and storage analysis, reconstruction, validation, and VMD visualization. [Experiment protocol](Doc/FINAL_STUDY_PROTOCOL.md) · [Configuration](configs/final_study.json) · [Sources and contributions](SOURCES.md)

## 256-Atom VMD Animation

⏱ **Playback: 0:00–0:06 per loop** · [Open the MP4 player to see elapsed time](https://cdn.jsdelivr.net/gh/CharSong25/csci596-final@e2ce63b2af6d8716dfc63fbcad02f58367d15ca2/assets/final_sampling_tradeoff_v1/sampling_comparison.mp4)

![256-atom simulation at three trajectory output intervals](assets/final_sampling_tradeoff_v1/sampling_comparison.gif)

The panels show the same trajectory from LJ time 5 to 7 (seed 13597, timestep 0.005), with snapshots saved every 1, 10, or 100 steps. They share one camera, kinetic-energy color scale, and timeline. Each panel holds the latest saved positions and energies until its next snapshot.

[MP4](assets/final_sampling_tradeoff_v1/sampling_comparison.mp4) · [Animation validation](results/final_sampling_tradeoff_v1/full/animation_validation.json) · [Animation reproduction](Doc/FINAL_STUDY_PROTOCOL.md#reproducing-the-vmd-preview)

The [108-atom presentation prototype](Doc/PROJECT_DETAILS.md) documents the preliminary experiments and validation.
