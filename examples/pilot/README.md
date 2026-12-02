# Recorded pilot input and output

`md.in` is the input used for `108_atoms_stdout.txt`:

- FCC cells: 3 × 3 × 3 (108 atoms)
- Number density: 0.8
- Initial temperature: 1.0
- Integration timestep: 0.005
- Integration steps: 5000
- Reporting interval: 1 step

The unmodified course `md.c` was compiled with MSVC optimization and run locally on November 18, 2026. Its fixed seed is defined inside the original code. Each numeric stdout row contains simulation time, global temperature, potential energy per atom, and total energy per atom. The final execution-time line is ignored during analysis.

No per-atom velocities or kinetic energies appear in this stdout. The pilot is a global-temperature sampling example. The analysis window (reduced time 5–25) is exploratory, with no demonstrated equilibration claim.

Run `python scripts/analyze_pilot.py` from the repository root to recalculate the six sampling conditions. See the repository-level `SOURCES.md` for attribution and limitations.
