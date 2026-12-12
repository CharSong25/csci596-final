"""Plot a representative atom from the final study's 100-step schedule."""
import argparse
import json
import re
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from final_analysis import METHODS, ROOT, reconstruct, time_to_step
from plot_final_study import BLUE, INK, MUTED, ORANGE, save, style_axes
from run_final_study import sha256_file
from run_prototype import load_trajectory


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-label", default="full", help="label of the completed full run")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.run_label):
        parser.error("invalid run label")
    study = Path("final_sampling_tradeoff_v1")
    result_dir = ROOT / "results" / study / args.run_label
    summary = json.loads((result_dir / "summary.json").read_text(encoding="utf-8"))
    if summary["status"] != "PASS" or summary["mode"] != "full":
        raise ValueError("Use a completed full study")
    seed, stride = 13597, 100
    reference_record = next(r for r in summary["references"] if r["role"] == "main" and r["seed"] == seed)
    case = next(r for r in summary["metrics"] if r["role"] == "main" and r["seed"] == seed
                and r["interval_steps"] == stride and r["offset_steps"] == 0)
    raw = ROOT / "data/raw" / study / args.run_label / f"main_seed_{seed}"
    reference_path = raw / "dense.bin"
    if sha256_file(reference_path) != reference_record["reference_sha256"]:
        raise ValueError("Dense trajectory differs from the recorded reference")
    sample_path = raw / case["sample_file"]
    if sample_path.stat().st_size != case["sampled_bytes"]:
        raise ValueError("Sparse trajectory size differs from the recorded measurement")
    header, dense_data = load_trajectory(reference_path)
    _, sparse_data = load_trajectory(sample_path)
    dt = header["dt"]
    saved_steps = np.arange(0, len(dense_data), stride)
    if not np.array_equal(sparse_data, dense_data[saved_steps]):
        raise ValueError("Sparse frames do not match the scheduled reference frames")
    # Each atom contributes x, y, z, vx, vy, vz, and kinetic energy.
    dense = dense_data[:, 10::7]
    sparse = sparse_data[:, 10::7]
    window = summary["config"]["analysis_window"]
    start = time_to_step(window["start_time"], dt)
    end = time_to_step(window["end_time"], dt)
    in_window = (saved_steps >= start) & (saved_steps <= end)
    peaks = dense[start:end + 1].max(axis=0)
    shortfalls = 1 - sparse[in_window].max(axis=0) / peaks
    atom = int(np.argmin(np.abs(shortfalls - np.median(shortfalls))))
    peak_step = start + int(dense[start:end + 1, atom].argmax())
    center = stride * round(peak_step / stride)
    steps = np.arange(max(start, center - 2 * stride), min(end, center + 2 * stride) + 1)
    shown = (saved_steps >= steps[0]) & (saved_steps <= steps[-1])
    hold, linear = (reconstruct(saved_steps, sparse[:, [atom]], steps, method)[:, 0]
                    for method in METHODS)

    fig, ax = plt.subplots(figsize=(9.2, 5.1))
    fig.subplots_adjust(left=0.11, right=0.96, bottom=0.19, top=0.72)
    fig.suptitle("A kinetic-energy peak between saved snapshots",
                 x=0.11, y=0.96, ha="left", color=INK, fontweight="bold", fontsize=18)
    fig.text(0.11, 0.865,
             f"256 atoms  |  Atom index {atom}  |  Seed {seed}  |  Save every {stride} steps",
             color=MUTED, fontsize=11)
    times = steps * dt
    ax.plot(times, dense[steps, atom], color=INK, lw=2, label="Dense reference")
    ax.step(times, hold, where="post", color=ORANGE, lw=1.8, ls="--", label="Hold previous")
    ax.plot(times, linear, color=BLUE, lw=1.9, label="Linear interpolation")
    ax.scatter(saved_steps[shown] * dt, sparse[shown, atom], color=INK, s=43,
               facecolors="white", linewidths=1.35, zorder=5, label="Saved samples")
    style_axes(ax, "", "Kinetic energy (LJ)")
    ax.set_xlabel("Simulation time (LJ)")
    ax.set_ylim(top=peaks[atom] * 1.32)
    ax.set_xticks(saved_steps[shown] * dt)
    ax.annotate(f"Reference peak: {peaks[atom]:.2f} LJ",
                (peak_step * dt, peaks[atom]), xytext=(9, 15),
                textcoords="offset points", color=INK,
                arrowprops={"arrowstyle": "->", "color": INK, "lw": 0.8})
    fig.legend(*ax.get_legend_handles_labels(), loc="upper left", bbox_to_anchor=(0.10, 0.82),
               ncol=4, frameon=False, fontsize=10)
    fig.text(0.11, 0.057,
             "Atom selected by peak shortfall closest to the median for this sampling schedule.",
             color=MUTED, fontsize=9)
    output = args.output or ROOT / "assets" / study
    output.mkdir(parents=True, exist_ok=True)
    stem = "final_atom_energy_trace"
    save(fig, output, stem)
    svg = output / f"{stem}.svg"
    svg.write_bytes(re.sub(rb"[ \t]+(?=\r?\n)", b"", svg.read_bytes()))
    print(f"Atom {atom}: peak {peaks[atom]:.4f} LJ at t={peak_step * dt:.3f}, "
          f"sampled-window peak shortfall {shortfalls[atom]:.2%}")


if __name__ == "__main__":
    main()
