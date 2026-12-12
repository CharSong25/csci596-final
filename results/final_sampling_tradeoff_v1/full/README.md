# Full 256-atom experiment

The complete experiment finished locally with **6 reference trajectories, 96 sampling conditions, and 192 reconstruction evaluations**. The main timestep was 0.005 and the sensitivity timestep was 0.0025. Each timestep used the same three seeds and physical sampling schedules. The analysis window was reduced LJ time 5–25.

## Main timestep

| Output interval (LJ time) | Storage saved | System-wide sample mean error | Peak shortfall P90 | Hold RMSE (LJ) | Linear RMSE (LJ) |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 0.005 | 0.00% | 0.0000% | 0.00% | 0.0000 | 0.0000 |
| 0.025 | 80.00% | 0.0031% | 2.49% | 0.1461 | 0.0280 |
| 0.050 | 90.00% | 0.0093% | 9.08% | 0.2970 | 0.0980 |
| 0.125 | 95.99% | 0.1021% | 26.59% | 0.5576 | 0.3281 |
| 0.250 | 97.99% | 0.2011% | 39.24% | 0.6963 | 0.5078 |
| 0.500 | 98.99% | 0.2882% | 51.33% | 0.7780 | 0.6295 |

Each row averages sampling offsets within each seed and then averages the three seeds equally. P90 is computed across atoms within each condition before averaging. For interval 0.500, the individual main-run conditions span **0.0350–0.6816%** mean error and **49.79–53.96%** peak shortfall P90.

At the finer timestep, the P90 values for physical intervals 0.050 and 0.500 were **9.28%** and **51.93%**, compared with **9.08%** and **51.33%** at the main timestep. Storage savings at each timestep use that timestep's own dense reference size. Linear interpolation reduced RMSE in all 93 sparse conditions. The three fully sampled main-timestep controls had zero error with both reconstruction methods. Peak shortfall uses the same saved values for both methods.

## Supplementary checks

Both checks reuse the three dense references at timestep 0.005 and the same LJ time window of 5–25. They subsample those trajectories in memory.

### System-wide and per-atom mean errors

The system-wide metric compares one mean over all atoms and times. For the per-atom metrics, compute each atom's relative error against its own dense time average, then take the median and P90 across the 256 atoms. The table averages the original three offsets within each seed and then weights the three seeds equally.

| Relative error | Save every 10 steps | Save every 100 steps |
| --- | ---: | ---: |
| System-wide mean kinetic energy | 0.0093% | 0.2882% |
| Per-atom mean kinetic energy, median | 0.0750% | 7.17% |
| Per-atom mean kinetic energy, P90 | 0.1905% | 16.77% |

Individual atom means can differ substantially from their references even when the system-wide mean is close. Averaging over atoms lets errors in opposite directions offset one another.

### Sensitivity to the sampling offset

For each stride, every possible starting offset was evaluated for each of the three seeds. The range shows the smallest and largest per-condition P90 peak shortfall across the seed and offset combinations.

| Save every | All-offset conditions | Peak shortfall P90, original offsets | Peak shortfall P90, all offsets | Observed range, all offsets |
| --- | ---: | ---: | ---: | ---: |
| 10 steps | 30 | 9.08% | 8.87% | 7.77–10.55% |
| 100 steps | 300 | 51.33% | 51.23% | 46.95–55.32% |

Across all tested offsets, the 100-step schedule shows much larger peak shortfalls. The conditions reuse the same three trajectories and measure sensitivity to sampling phase within those runs.

See the [per-condition CSV](sampling_offset_metrics.csv) and [summary](sampling_offset_summary.json). With the dense trajectories available, regenerate the tables using [analyze_sampling_offsets.py](../../../scripts/analyze_sampling_offsets.py). Run `python scripts/analyze_sampling_offsets.py --run-label local_full` for an experiment saved under the label `local_full`. The command defaults to the published `full` run if no label is supplied. The CSV and JSON express errors as fractions.

## Figures

The first two figures use the measured size of the complete saved trajectory. Moving right on their log-scaled horizontal axes means saving less data. Lines average offsets within each seed, then weight the seeds equally. Shading shows the minimum and maximum across the observed seed and offset combinations at each interval.

![Mean-energy error and peak shortfall versus trajectory file size](../../../assets/final_sampling_tradeoff_v1/sampling_storage_tradeoff.png)

![Hold and linear interpolation RMSE at the same stored trajectory size](../../../assets/final_sampling_tradeoff_v1/reconstruction_at_equal_storage.png)

![Sampling and reconstruction errors by physical output interval for the two integration timesteps](../../../assets/final_sampling_tradeoff_v1/timestep_sensitivity.png)

Vector figures: [Storage tradeoff](../../../assets/final_sampling_tradeoff_v1/sampling_storage_tradeoff.svg), [Reconstruction](../../../assets/final_sampling_tradeoff_v1/reconstruction_at_equal_storage.svg), [Timestep sensitivity](../../../assets/final_sampling_tradeoff_v1/timestep_sensitivity.svg).

Regenerate the figures from the saved summary by running `python scripts/plot_final_study.py` from the repository root with the Python dependencies installed.

### A peak between saved snapshots

![Single-atom kinetic energy with a dense reference, saved samples, previous-value hold, and linear interpolation](../../../assets/final_sampling_tradeoff_v1/final_atom_energy_trace.png)

In the 100-step, zero-offset schedule for seed 13597, atom index 87 reached **3.32 LJ** at time **22.965 LJ**. The surrounding saved values were **0.71 LJ** at time 22.5 and **2.17 LJ** at time 23.0. The hold and the line between those points both miss the reference maximum. The atom was selected by its peak shortfall closest to the median for this schedule over the full analysis window.

[Vector figure](../../../assets/final_sampling_tradeoff_v1/final_atom_energy_trace.svg). With the recorded full-run trajectories available, run `python scripts/plot_atom_trace.py` to regenerate the figure. For a full run generated under a different label, use `--run-label local_full --output build/local_full_figures` with the actual run label.

## VMD animation

![VMD preview of the 256-atom trajectory at three output intervals](../../../assets/final_sampling_tradeoff_v1/sampling_comparison.gif)

The preview compares the zero-offset schedules that save every 1, 10, and 100 steps for seed 13597 at timestep 0.005. It covers LJ time 5–7 and shares the camera, timeline, and kinetic-energy scale across panels. Each panel holds the latest saved positions and energies. The render audit checked 46,080 VMD atom-frame records against the source trajectory.

[MP4](../../../assets/final_sampling_tradeoff_v1/sampling_comparison.mp4) · [Still image](../../../assets/final_sampling_tradeoff_v1/comparison_poster.png) · [Render validation](animation_validation.json)

## Verification and files

The run checked 11,982,336 atom states and matched the initial positions and velocities across timesteps for each seed. The largest departure from initial total energy was 0.000826 LJ per atom. A separate check verified all six dense file hashes, all measured file sizes, and the complete set of condition and method records. The trajectory files together occupied 1.30 GiB locally. Export and analysis took about 28 seconds in total, excluding setup and reporting.

See the [metrics CSV](metrics.csv), [configuration and validation summary](summary.json), and [experiment protocol](../../../Doc/FINAL_STUDY_PROTOCOL.md). The CSV repeats sampling and storage measurements once per reconstruction method for convenient filtering. Use one row per condition when comparing storage or sampling-only errors.
