"""Generate the final figures from a completed full-study summary."""
import argparse
from collections import defaultdict
import json
from pathlib import Path
from statistics import mean

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter, NullLocator
import numpy as np

from final_analysis import METHODS, ROOT, study_cases


BLUE = "#176387"
ORANGE = "#A44D20"
INK = "#172838"
MUTED = "#42566A"
MIB = 1024 ** 2


def condition_key(row):
    return row["role"], row["seed"], row["interval_time"], row["offset_time"]


def load_groups(path):
    summary = json.loads(path.read_text(encoding="utf-8"))
    if summary["status"] != "PASS" or summary["mode"] != "full":
        raise ValueError("Use a completed full study")
    cases = study_cases(summary["config"])
    rows = summary["metrics"]
    if (len(rows) != len(cases) or
            {condition_key(row) for row in rows} != {condition_key(case) for case in cases}):
        raise ValueError("Missing or duplicate sampling conditions")
    groups = defaultdict(list)
    for row in rows:
        groups[(row["role"], row["interval_time"])].append(row)
    return summary["config"], groups


def average_by_seed(rows, measure):
    values = defaultdict(list)
    for row in rows:
        values[row["seed"]].append(measure(row))
    return mean(mean(offsets) for offsets in values.values())


def plot_series(ax, groups, x_measure, y_measure, *, label, color, marker, linestyle="-"):
    x = [average_by_seed(rows, x_measure) for rows in groups]
    y = [average_by_seed(rows, y_measure) for rows in groups]
    bounds = [[min(values), max(values)] for values in
              ([y_measure(row) for row in rows] for rows in groups)]
    low, high = np.array(bounds).T
    ax.fill_between(x, low, high, color=color, alpha=0.14, linewidth=0)
    line, = ax.plot(x, y, label=label, color=color, marker=marker, linestyle=linestyle,
                    linewidth=2.15, markersize=5.5, markeredgecolor="white",
                    markeredgewidth=0.75, clip_on=False, zorder=3)
    return line, x, y


def save(fig, folder, filename):
    fig.savefig(folder / f"{filename}.png", dpi=180)
    fig.savefig(folder / f"{filename}.svg", metadata={"Date": None})
    plt.close(fig)


def style_axes(ax, title, y_label):
    ax.set_title(title, loc="left", fontweight="bold", color=INK, pad=11)
    ax.set_ylabel(y_label)
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", linewidth=0.7, color="#DDE5ED")
    ax.tick_params(axis="both", length=0, pad=6)
    ax.set_axisbelow(True)


def file_mib(row):
    return row["sampled_bytes"] / MIB


def mean_error_pct(row):
    return 100 * row["sample_mean_relative_error"]


def peak_shortfall_pct(row):
    return 100 * row["peak_shortfall_p90"]


def hold_rmse(row):
    return row["reconstruction"][METHODS[0]]["rmse_LJ"]


def linear_rmse(row):
    return row["reconstruction"][METHODS[1]]["rmse_LJ"]


def size_axis(ax, sizes):
    ax.set_xscale("log")
    ax.set_xticks(sizes)
    ax.xaxis.set_major_formatter(FuncFormatter(lambda value, _: f"{value:.2g}"))
    ax.xaxis.set_minor_locator(NullLocator())
    ax.set_xlim(max(sizes) * 1.16, min(sizes) / 1.16)
    ax.set_xlabel("Saved trajectory size (MiB, log scale)")


def label_point(ax, x, y, label, offset, color):
    ax.annotate(label, (x, y), xytext=offset, textcoords="offset points",
                ha="right", va="center", color=color, fontsize=10,
                arrowprops={"arrowstyle": "-", "color": color, "lw": 0.8})


def sampling_figure(main, folder, dt):
    fig, axs = plt.subplots(1, 2, figsize=(10.6, 4.9))
    fig.subplots_adjust(left=0.095, right=0.97, bottom=0.21, top=0.75, wspace=0.32)
    fig.suptitle("Sparse output preserves the mean better than atomic peaks",
                 x=0.095, y=0.96, ha="left", fontweight="bold", color=INK, fontsize=18)
    max_savings = 100 * average_by_seed(main[-1], lambda row: row["storage_saved_fraction"])
    fig.text(0.095, 0.86,
             f"256 atoms  •  Integration timestep {dt:g}  •  Up to {max_savings:.2f}% storage saved",
             color=MUTED)
    fig.text(0.095, 0.055,
             "Lines show seed averages. Shading shows the observed minimum and maximum across seeds and offsets.",
             color=MUTED, fontsize=9)
    specs = [
        ("Mean kinetic energy", "Sample mean relative error (%)", mean_error_pct, BLUE, "o"),
        ("Per-atom peaks", "Peak shortfall P90 (%)", peak_shortfall_pct, ORANGE, "s"),
    ]
    for ax, (title, ylabel, metric, color, marker) in zip(axs, specs):
        _, x, y = plot_series(ax, main, file_mib, metric, label=title,
                              color=color, marker=marker)
        style_axes(ax, title, ylabel)
        size_axis(ax, x)
        ax.set_ylim(top=max(metric(row) for group in main for row in group) * 1.12)
        label_point(ax, x[-1], y[-1], f"{y[-1]:.2f}%", (-22, 8), color)
    save(fig, folder, "sampling_storage_tradeoff")


def reconstruction_figure(main, folder, dt):
    fig, ax = plt.subplots(figsize=(8.8, 5.15))
    fig.subplots_adjust(left=0.12, right=0.96, bottom=0.20, top=0.73)
    fig.suptitle("Linear interpolation reduces reconstruction error",
                 x=0.12, y=0.955, ha="left", fontweight="bold", color=INK, fontsize=18)
    fig.text(0.12, 0.855, f"256 atoms  •  Integration timestep {dt:g}  •  Both methods use the same saved frames",
             color=MUTED)
    hold, x, _ = plot_series(ax, main, file_mib, hold_rmse, label="Hold previous value",
                             color=ORANGE, marker="s", linestyle="--")
    linear, _, _ = plot_series(ax, main, file_mib, linear_rmse, label="Linear interpolation",
                               color=BLUE, marker="o")
    style_axes(ax, "", "Kinetic-energy RMSE (LJ)")
    size_axis(ax, x)
    fig.legend(handles=[hold, linear], loc="upper left", bbox_to_anchor=(0.112, 0.815),
               ncol=2, borderaxespad=0.35)
    fig.text(0.12, 0.055, "Shading shows the observed minimum and maximum across seeds and offsets.",
             color=MUTED, fontsize=9)
    save(fig, folder, "reconstruction_at_equal_storage")


def timestep_figure(main, fine, folder, main_dt, fine_dt):
    fig, axs = plt.subplots(2, 2, figsize=(10.6, 7.7), sharex=True)
    fig.subplots_adjust(left=0.093, right=0.97, top=0.775, bottom=0.145,
                        wspace=0.34, hspace=0.43)
    fig.suptitle("Sampling errors at matched output intervals",
                 x=0.093, y=0.964, ha="left", fontweight="bold", color=INK, fontsize=18)
    fig.text(0.093, 0.90, "256 atoms  •  Each timestep is scored against its own dense reference",
             color=MUTED)
    specs = [
        ("Mean kinetic energy", "Sample mean relative error (%)", mean_error_pct),
        ("Per-atom peaks", "Peak shortfall P90 (%)", peak_shortfall_pct),
        ("Previous-value hold", "Kinetic-energy RMSE (LJ)", hold_rmse),
        ("Linear interpolation", "Kinetic-energy RMSE (LJ)", linear_rmse),
    ]
    for ax, (title, ylabel, metric) in zip(axs.flat, specs):
        coarse_line, x, _ = plot_series(ax, main, lambda row: row["interval_time"], metric,
                                        label=f"Integration timestep {main_dt:g}",
                                        color=BLUE, marker="o")
        fine_line, _, _ = plot_series(ax, fine, lambda row: row["interval_time"], metric,
                                       label=f"Integration timestep {fine_dt:g}",
                                       color=ORANGE, marker="s", linestyle="--")
        style_axes(ax, title, ylabel)
    rmse_top = max(ax.get_ylim()[1] for ax in axs[1])
    for ax in axs[1]:
        ax.set_ylim(top=rmse_top)
        ax.set_xscale("log")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{interval:g}" for interval in x])
        ax.xaxis.set_minor_locator(NullLocator())
        ax.set_xlabel("Output interval (LJ time, log scale)")
    fig.legend(handles=[coarse_line, fine_line], loc="upper left",
               bbox_to_anchor=(0.085, 0.87), ncol=2, borderaxespad=0.35)
    fig.text(0.093, 0.047,
             "Shading shows the observed range across seeds and offsets. The shortest matched interval still skips",
             color=MUTED, fontsize=9)
    fig.text(0.093, 0.024, "every other frame of the finer reference.", color=MUTED, fontsize=9)
    save(fig, folder, "timestep_sensitivity")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--summary", type=Path,
                        default=ROOT / "results/final_sampling_tradeoff_v1/full/summary.json")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    config, groups = load_groups(args.summary)
    folder = args.output or ROOT / config["outputs"]["assets_directory"]
    folder.mkdir(parents=True, exist_ok=True)
    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 10.5,
        "text.color": INK, "axes.labelcolor": INK, "xtick.color": MUTED, "ytick.color": MUTED,
        "axes.edgecolor": "#98A8B8", "axes.spines.top": False, "axes.spines.right": False,
        "legend.frameon": False, "svg.hashsalt": "csci596-final-study",
    })
    dt = {run["role"]: run["dt"] for run in config["reference_runs"]}
    intervals = sorted(schedule["interval_time"] for schedule in config["sampling_schedules"])
    main_groups = [groups[("main", interval)] for interval in intervals]
    fine_groups = [groups[("timestep_sensitivity", interval)] for interval in intervals]
    sampling_figure(main_groups, folder, dt["main"])
    reconstruction_figure(main_groups, folder, dt["main"])
    timestep_figure(main_groups, fine_groups, folder, dt["main"], dt["timestep_sensitivity"])
    print(f"Wrote 3 figures in PNG and SVG to {folder}")


if __name__ == "__main__":
    main()
