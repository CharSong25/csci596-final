# Final Study Protocol

**Char Song — CSCI 596. Design fixed December 10, 2026.**

The [full 256-atom study](../results/final_sampling_tradeoff_v1/full/README.md) completed all six reference runs and 96 sampling conditions. The [final configuration](../configs/final_study.json) is used by the dedicated [final runner](../scripts/run_final_study.py).

## Objective and scope

The study reports how kinetic-energy errors and storage savings change with the trajectory output interval. Readers can use the tradeoff curves to choose an interval for their own accuracy needs. The study applies no universal pass/fail threshold.

Retain the supplied Lennard-Jones force, integration, and periodic-boundary routines. Sampling operates on saved data and does not alter dynamics. This is an offline analysis of a fixed observation window, not a demonstration of thermal equilibrium or a new MD algorithm. The existing 108-atom prototype remains a separate preliminary result.

## Experimental matrix

All times and energies use reduced LJ units; mass is one and atomic kinetic energy is K_i(t) = |v_i(t)|^2 / 2.

| Setting | Fixed choice |
| --- | --- |
| System | FCC 4 x 4 x 4 unit cells, 256 atoms, density 0.8 |
| Initial temperature parameter | 1.0; report measured temperature rather than assuming it stays at this value |
| Seeds | 13597, 27011, 5783 |
| Main integration timestep | 0.005; 5,200 steps |
| Sensitivity timestep | 0.0025; 10,400 steps |
| Complete reference duration | time 0 through 26, both endpoints included |
| Analysis window | time 5 through 25, both endpoints included |
| Physical output intervals | 0.005, 0.025, 0.05, 0.125, 0.25, 0.5 |

For each seed, both timesteps must start from the same positions and velocities; verify this instead of relying only on the seed label. Save every integration step for each reference.

Sampling schedules are t = offset + j * interval for integer j >= 0 and t <= 26. Physical offsets are explicitly listed in the JSON. They are derived once from main-run step offsets {0, floor(s/2), s-1}, deduplicated, then held fixed in physical time for the sensitivity run. Do not recompute offsets independently from the smaller timestep's stride. Convert times to integer step indices and validate exact alignment within floating-point tolerance before indexing.

There are 16 schedules per reference, 3 seeds and 2 timesteps: **6 reference runs and 96 derived sampling conditions**, each evaluated with two reconstruction methods (192 method-condition evaluations). Runs sharing a seed across timesteps are paired; sampling conditions and reconstruction methods are not independent repeats. At dt = 0.0025, even the shortest matched output interval (0.005) skips reference frames; retain the full native reference as the separate zero-error baseline.

## Common window and reconstruction

Evaluate both reconstruction methods at the same native reference times in [5, 25] for each reference run. All atoms and all these times receive equal weight. Both methods must use the identical sampled file. The sensitivity run has a finer evaluation grid; cross-timestep comparisons concern trends and statistics relative to each run's own reference, not pointwise trajectory agreement.

- **Previous-value hold:** use the latest scheduled saved energy at or before the evaluation time.
- **Linear energy interpolation:** interpolate each atom's scalar energy between the immediately preceding and following scheduled saved frames. This is not velocity interpolation followed by energy recomputation.
- At a saved time both methods return that saved value exactly. Require a saved time at or before 5 and at or after 25 for every schedule. Forbid extrapolation and dense-reference fallback.
- Extending recording to 26 provides bracketing frames for every selected schedule. Use regular scheduled frames only; do not insert special endpoint frames. All bracketing frames are charged to storage.
- Interpolation is offline and uses a future saved observation. It does not simulate additional dynamics. Because a line segment cannot exceed its endpoint values, interpolation does not recover an unsaved higher peak. Compare reconstruction error separately from sampled-peak retention.

## Metric definitions

Let R be the dense per-atom energies at native reference times in [5, 25], S the scheduled saved energies whose times lie in [5, 25], and H a reconstructed energy array on exactly R's grid. Frames outside the window support reconstruction but do not enter the sampled-mean or sampled-peak metrics.

| Metric | Definition |
| --- | --- |
| Sample-mean relative error | abs(mean(S) - mean(R)) / abs(mean(R)), over all selected times and atoms |
| Per-atom peak shortfall | (max_t R_i - max_t S_i) / max_t R_i, separately for each atom |
| Peak summaries | Median and P90 across those atomic shortfall fractions, within each condition |
| Reconstruction RMSE | sqrt(mean((H - R)^2)), over all evaluation times and atoms; report in LJ energy units |
| Reconstruction NRMSE | RMSE / population_std(R), using one shared denominator for both methods within a reference |
| Storage saved fraction | 1 - sampled_file_bytes / reference_file_bytes |

Report fractions as percentages only with explicit labels. P90 is a percentile of atomic peak shortfalls, not a fraction of missed events. Sample-mean error is computed from saved observations, not reconstructed curves, and therefore is shared by both methods. If reconstructed-mean error is added later, give it a separate name.

Reject an empty sample window. Require positive reference atomic peaks for relative peak metrics; if mean(R) is zero, report relative mean error as undefined. If std(R) is zero, define NRMSE as zero only when RMSE is also zero, otherwise undefined. Preserve absolute RMSE in either case. Never silently divide by a small substitute constant.

## Storage and timing

Measure actual bytes of complete files spanning time 0 through 26, including JSON header and all regularly sampled frames, even those outside the analysis window. Reference and sparse files use the same mdts_f64_le_v1 format: float64 time/global properties and each atom's position, velocity and kinetic energy, with fixed atom row identity. Do not compare energy-only files against full-state reference files.

Both reconstruction methods reuse the same sparse file and thus have identical trajectory storage cost. Exclude temporary reconstructed arrays, plots, animations and the implementation's total working-disk footprint from this trajectory-size metric. Report measured bytes and frame counts, not just the idealized inverse-interval ratio. Compare relative savings within each timestep and absolute bytes at matched physical schedules across timesteps.

Storage is the primary cost measurement. Optional local buffered I/O timings are supplementary and must disclose repetitions and cache involvement. Offline subsampling does not reduce reference simulation force computations; do not claim MD speedup from smaller output files.

## Validation, aggregation and interpretation

Before the full batch, run one 256-atom main configuration to check numerical diagnostics, elapsed time and disk use. Validate finite values, frame count, timestep grid, atom identity, periodic positions, K = |v|^2/2, global energy identities, initial-state agreement across timesteps, and momentum. Record total-energy variation/drift with its definition. Numerical implementation guards are separate from scientific sampling-accuracy thresholds.

Inspect temperature and energy traces. Time [5, 25] is a preselected observation window; do not call it equilibrium without additional evidence. If instability or an invalid window requires a design change, document the reason and revised configuration before the final batch; do not select a window or seed because it improves the desired result.

Retain all condition-wise measurements. For each interval/timestep/method, average offsets within each seed, then give equal weight to the three seeds. Show individual-seed curves or their range, plus offset sensitivity (e.g. per-seed minimum/maximum). Three seeds support a small descriptive study, not a strong population-level uncertainty claim. Do not treat atoms, offsets, or reconstruction variants as independent runs. Compute peak percentiles within each condition before aggregating; label that order.

For timestep sensitivity, compare energy diagnostics, distributions/statistics and the direction/scale of tradeoff curves relative to each timestep's own dense record. Long chaotic trajectories are not required to stay atom-by-atom identical. Two timestep choices are a sensitivity check, not a proof of convergence or physical truth.

## Planned outputs and implementation handoff

Use the new output directories in the JSON; do not overwrite prototype results. Preserve the exact config, source revision or hashes, raw-file hashes, platform/compiler/dependency versions, condition metrics and validation records. Large raw data stay ignored by Git; provide regeneration instructions.

Final plots should cover sampling mean/peak error versus storage saved, hold/interpolation RMSE and NRMSE at matched storage, and timestep sensitivity with seed/offset variability. The final VMD preview uses a fixed camera, energy scale and physical timeline; it is illustrative evidence alongside quantitative results.

## Analysis implementation and checks

[final_analysis.py](../scripts/final_analysis.py) validates physical schedules and implements the shared sampling metrics, actual-byte storage accounting, previous-value hold and scalar-energy interpolation. Reconstruction receives only saved samples; dense reference values are used for scoring and integrity validation. Undefined normalized metrics are returned as null rather than NaN or infinity.

[Known-answer tests](../tests/test_final_analysis.py) cover constant and linear signals, an unsaved pulse, a case where interpolation is worse, multiple atoms, shifted schedules, support frames outside the analysis window, exact saved times, forbidden extrapolation, invalid data, peak percentiles, degenerate normalization, physical-time alignment and storage accounting. On December 10, all 18 new checks and the existing 8 tests passed (26 total). A separate integration check reused seed 13597's existing 108-atom reference at strides 1, 10 and 100 with offset zero: sampling metrics and hold NRMSE matched the previous implementation within numerical tolerance. This was a prototype-data check, not a new final experiment.

From the repository root, validate the design without starting MD:

```sh
python scripts/final_analysis.py --check-config
```

Run known-answer and existing checks:

```sh
python -m unittest discover -s tests -v
```

## Running the study

Run the following from the repository root on Windows with Python 3.10 or later and Visual Studio C++ build tools. Use a Python environment with the dependencies in [requirements.txt](../requirements.txt).

```powershell
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
./scripts/build_export.ps1
python scripts/run_final_study.py --mode smoke --run-label local_smoke
```

The smoke run checks one 256-atom reference and its 16 sampling schedules. Run the full matrix under a fresh label, then regenerate the figures from that run's summary.

```powershell
python scripts/run_final_study.py --mode full --run-label local_full
python scripts/plot_final_study.py --summary results/final_sampling_tradeoff_v1/local_full/summary.json --output build/local_full_figures
```

Use a new label for each repeated run. The full matrix produces about 1.30 GiB of local trajectories under `data/raw/`. The runner validates dense and sparse files, records metrics and provenance, and checks that each seed starts with matching positions and velocities at both timesteps. To regenerate the submitted figures directly from the saved results, run `python scripts/plot_final_study.py --output build/saved_final_figures`.

## Reproducing the VMD preview

After generating the full run with label `local_full` in the previous section, use that same label for geometry preparation, VMD rendering, and animation assembly. Pass the paths to your local VMD and FFmpeg executables.

```powershell
python scripts/prepare_final_animation.py --run-label local_full
./scripts/render_prototype.ps1 -Final -RunLabel local_full -VmdExe 'C:/path/to/vmd.exe'
python scripts/package_animation.py --final --run-label local_full --ffmpeg 'C:/path/to/ffmpeg.exe'
```

Preparation verifies the dense reference against the hash in the selected run's summary. Assembly checks the coordinates and per-frame User-field energies imported into VMD. For `local_full`, the GIF, MP4, and still image go to `build/final_sampling_tradeoff_v1/local_full/animation/`. The validation record goes to `results/final_sampling_tradeoff_v1/local_full/animation_validation.json`. Replace `local_full` with your label in all three commands when reproducing a different run.
