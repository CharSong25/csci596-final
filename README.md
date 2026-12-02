# How Often Should We Save an MD Trajectory?

**Char Song — CSCI 596 Final Project**

## Problem

Saving fewer MD snapshots reduces data size, but may hide rapid changes in atomic kinetic energy. How much information is lost as we save less frequently?

## Method

- Extend the **HW7 kinetic-energy coloring** idea using the course Lennard-Jones MD code.
- Keep the **integration timestep fixed** and compare different output intervals from the **same trajectory**.
- Measure energy errors, missed peaks, and file size; illustrate differences with **VMD animations** using a consistent color scale.

## Current Progress

A working **108-atom prototype** covers **3 random seeds and 48 sampling conditions**. Initial results show that mean energy can remain close while individual peaks are underestimated. Numerical checks and a comparison animation are available.

## Expected Outcomes

An accuracy-versus-storage comparison, guidance for choosing an output interval for **mean energy versus individual peaks**, and a reproducible visualization workflow. Recommendations will be limited to the tested conditions.

## Planned Final Study

- Expand to **256 atoms** and check timestep sensitivity, matching output intervals in **physical simulation time** across timesteps.
- At the **same saved snapshots and storage budget**, compare holding the latest saved kinetic-energy value with linear interpolation between saved values. This tests how reconstruction choice affects error under sparse sampling.
- Identify output intervals that meet stated error tolerances for mean energy and per-atom peaks, then document the tradeoffs and limitations in the final report.

These extensions are planned; the results below describe the current prototype.

## Prototype Preview

![Same simulation at three output intervals](assets/sampling_comparison.gif)

Same camera, color scale, and display timeline; each panel holds its latest saved snapshot. These are preliminary results.

[Detailed results and validation](Doc/PROJECT_DETAILS.md) · [Presentation notes](Doc/PRESENTATION_NOTES.md) · [Sources](SOURCES.md)
