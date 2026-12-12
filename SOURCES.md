# Sources and Attribution

- **CSCI596 Assignment 7, p. 1, Final-Project Ideas:** instructor-suggested kinetic-energy coloring; this project adds sampling experiments, error metrics, and cost evaluation.
- **CSCI596 Final Project, p. 1:** programming project, GitHub repository, and approximately one-minute presentation. [Local requirements](Doc/Final.pdf).
- **Aiichiro Nakano, VMD & OVITO Visualization of Molecular Dynamics, pp. 5–6 and 26–28:** XYZ export, dynamic User-field coloring, and Tcl scripting. [Lecture](https://aiichironakano.github.io/cs596/VMD.pdf).
- Course material on MD, scalability, and in situ analysis informs numerical checks and the separation of simulation and downstream costs.

## Supplied code and new work

`src/baseline/md.c` and `src/baseline/md.h` are copied **without modifications** from the instructor-provided HW7 package. They are baseline code, not original project work. Original comments are retained; no new license is asserted for supplied materials.

New work includes the per-atom export wrapper, seed control, interval/offset analysis, hold and interpolation comparison, validation, scientific figures, VMD scalar-color scripts, video assembly, tests, and project documentation. `src/md_export.c` includes the intact course functions and provides a new entry point. The course code supplies the force, integration, and boundary routines. The [256-atom results](results/final_sampling_tradeoff_v1/full/README.md) include the timestep sensitivity checks.

## Per-atom prototype

The current prototype uses 108 atoms, 5001 reference frames per seed, three seeds, six intervals, and up to three offsets (48 conditions). Position, velocity, and energy are exported at complete integration steps. Results and exact validation diagnostics are in `results/prototype/`.

The analysis window is exploratory. Holding the last saved value defines the time-series error; changing the reconstruction strategy could change that metric. Peak percentiles are computed across atoms within each condition and then averaged. Actual sampled binary file sizes are measured; buffered read/write timing includes OS caching and is not a force-kernel speedup measurement.

Scientific image panels are rendered by VMD 1.9.3 TachyonInternal, not painted by the composition code. Pillow adds labels and dividers, and FFmpeg encodes the MP4. Dynamic energy values and coordinates were round-tripped from VMD for validation. GIF and MP4 compression are presentation formats, not numerical data.

## Recorded pilot

The included stdout was recorded locally on November 18, 2026 from the original course program compiled with MSVC optimization. Input: 108 atoms, density 0.8, initial temperature 1.0, timestep 0.005, 5000 steps, output every step. The input is included verbatim.

Analysis uses global temperature, not per-atom energy, over reduced time 5–25 inclusive. Steps divisible by each interval are selected from the same record, with zero offset. Values are rounded to six decimals by the course program. The window is exploratory; equilibrium has not been established. Sample count is not a measurement of actual trajectory bytes. Single-seed and phase dependence limit interpretation.

## Planned implementation references

- [VMD 1.9.3 coloring methods](https://www.ks.uiuc.edu/Research/vmd/vmd-1.9.3/ug/node85.html): per-atom, per-timestep User fields.
- [GROMACS output control](https://manual.gromacs.org/2026.4/user-guide/mdp-options.html#output-control): separate integration/output settings. GROMACS is background context, not a dependency. Online accumulated statistics can be preserved independently of trajectory output frequency.
