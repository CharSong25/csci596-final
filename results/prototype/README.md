# Per-atom presentation prototype results

These measurements describe the 108-atom presentation prototype. For the completed 256-atom study and timestep comparison, see the [final results](../final_sampling_tradeoff_v1/full/README.md).

108 atoms, density 0.8, initial temperature 1.0, timestep 0.005. Three seeds: 13597, 27011, 5783. Each reference has 5001 frames; metrics use steps 1000–5000 inclusively (reduced time 5–25). This window is exploratory; equilibrium has not been established.

Six intervals and three offsets for each coarse interval give 48 conditions. Every condition uses a subsample of its seed’s reference trajectory.

| Interval | NRMSE | Median peak shortfall (%) | P90 peak shortfall (%) | Mean deviation (%) | File size (MiB) |
| --- | ---: | ---: | ---: | ---: | ---: |
| 1 | 0.000 | 0.00 | 0.00 | 0.000 | 28.998 |
| 5 | 0.238 | 0.52 | 2.48 | 0.003 | 5.801 |
| 10 | 0.483 | 2.07 | 7.99 | 0.008 | 2.901 |
| 25 | 0.905 | 8.64 | 26.55 | 0.233 | 1.162 |
| 50 | 1.131 | 18.84 | 38.79 | 0.564 | 0.582 |
| 100 | 1.264 | 29.75 | 50.43 | 1.073 | 0.292 |

Entries are unweighted means over configurations at each interval. Peak percentiles are computed across atoms **within each configuration**, then averaged across seeds/offsets. P90 shortfall is not the fraction of atoms or events missed. NRMSE uses a last-saved-value hold and the standard deviation of all reference per-atom energy samples in the common window.

File sizes are measured using the same binary header plus float64 fields (global properties, position, velocity, and energy). Timing fields in metrics.csv use medians of three local buffered writes/reads; OS cache is involved, and no fsync or simulation-kernel speedup is claimed.

## Validation

- 3 × 5001 × 108 = 1,620,324 atom states checked for finite values and kinetic-energy consistency.
- Time grid, periodic coordinates, system energy identities, and total momentum checked.
- For seed 13597, exported global properties agree with rounded original-course stdout within 5.1e-7.
- Maximum change in total energy per atom is below 0.001 reduced LJ across the three runs; this is a numerical diagnostic, not a proof of physical accuracy.

## Prototype data files

The [summary](summary.json) and [metrics table](metrics.csv) contain the per-condition prototype results and numerical checks. The [animation audit](animation_validation.json) records the VMD data round-trip checks.
