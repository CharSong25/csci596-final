"""Reuse the main reference trajectories to compare all offsets at two intervals."""

import argparse
import csv
import json
from pathlib import Path
import re
from statistics import mean

import numpy as np

from final_analysis import ROOT, time_to_step
from run_final_study import sha256_file
from run_prototype import load_trajectory


STUDY = "final_sampling_tradeoff_v1"
INTERVALS = (10, 100)
METRICS = (
    "system_mean_relative_error",
    "atom_mean_error_median",
    "atom_mean_error_p90",
    "peak_shortfall_p90",
)


def summarize(rows):
    by_seed = {}
    for row in rows:
        by_seed.setdefault(row["seed"], []).append(row)
    return {
        "conditions": len(rows),
        "metrics": {
            key: {
                "mean": mean(mean(row[key] for row in group) for group in by_seed.values()),
                "min": min(row[key] for row in rows),
                "max": max(row[key] for row in rows),
            }
            for key in METRICS
        },
    }


def analyze(summary, raw):
    refs = [ref for ref in summary["references"] if ref["role"] == "main"]
    window = summary["config"]["analysis_window"]
    planned = {(r["seed"], r["interval_steps"], r["offset_steps"]): r
               for r in summary["metrics"] if r["role"] == "main" and r["interval_steps"] in INTERVALS}
    rows = []
    for ref in refs:
        seed = ref["seed"]
        path = raw / f"main_seed_{seed}" / "dense.bin"
        if sha256_file(path) != ref["reference_sha256"]:
            raise ValueError(f"Reference trajectory differs from the recorded file for seed {seed}")
        header, trajectory = load_trajectory(path)
        dt = header["dt"]
        start = time_to_step(window["start_time"], dt)
        end = time_to_step(window["end_time"], dt)
        # Column 10 is the first atom's energy, followed by one energy every seven columns.
        energies = trajectory[start:end + 1, 10::7]
        dense_mean = energies.mean(axis=0)
        dense_peak = energies.max(axis=0)
        system_mean = energies.mean()
        if np.any(dense_mean <= 0) or np.any(dense_peak <= 0):
            raise ValueError("Relative errors require positive reference means and maxima")
        for stride in INTERVALS:
            for offset in range(stride):
                samples = energies[(offset - start) % stride::stride]
                if len(samples) == 0:
                    raise ValueError("A sampling offset has no frame in the analysis window")
                atom_errors = np.abs(samples.mean(axis=0) - dense_mean) / dense_mean
                peak_errors = (dense_peak - samples.max(axis=0)) / dense_peak
                row = {
                    "seed": seed,
                    "dt": dt,
                    "interval_steps": stride,
                    "offset_steps": offset,
                    "sample_count": len(samples),
                    "original_offset": (seed, stride, offset) in planned,
                    "system_mean_relative_error": float(abs(samples.mean() - system_mean) / system_mean),
                    "atom_mean_error_median": float(np.median(atom_errors)),
                    "atom_mean_error_p90": float(np.percentile(atom_errors, 90)),
                    "peak_shortfall_p90": float(np.percentile(peak_errors, 90)),
                }
                if row["original_offset"]:
                    prior = planned.pop((seed, stride, offset))
                    np.testing.assert_allclose(
                        [row["system_mean_relative_error"], row["peak_shortfall_p90"]],
                        [prior["sample_mean_relative_error"], prior["peak_shortfall_p90"]],
                        atol=1e-14, rtol=1e-12,
                    )
                rows.append(row)
    if planned:
        raise ValueError("Some original sampling conditions were omitted")
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-label", default="full", help="label of a completed full study")
    parser.add_argument("--output", type=Path, help="output folder for the CSV and JSON")
    args = parser.parse_args()
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", args.run_label):
        parser.error("invalid run label")
    results = ROOT / "results" / STUDY / args.run_label
    raw = ROOT / "data/raw" / STUDY / args.run_label
    summary = json.loads((results / "summary.json").read_text(encoding="utf-8"))
    if summary["status"] != "PASS" or summary["mode"] != "full":
        raise ValueError("Use a completed full study")
    rows = analyze(summary, raw)
    report = {
        "dt": next(r["dt"] for r in summary["config"]["reference_runs"] if r["role"] == "main"),
        "analysis_window": summary["config"]["analysis_window"],
        "units": "relative error fractions",
        "aggregation": "average offsets within each seed, then weight seeds equally",
        "intervals": {},
    }
    for stride in INTERVALS:
        group = [row for row in rows if row["interval_steps"] == stride]
        report["intervals"][stride] = {
            "original_offsets": summarize([row for row in group if row["original_offset"]]),
            "all_offsets": summarize(group),
        }
    output = args.output or results
    output.mkdir(parents=True, exist_ok=True)
    with (output / "sampling_offset_metrics.csv").open("w", encoding="utf-8", newline="") as dst:
        writer = csv.DictWriter(dst, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
    (output / "sampling_offset_summary.json").write_text(
        json.dumps(report, indent=2, allow_nan=False) + "\n", encoding="utf-8"
    )
    print(f"Wrote {len(rows)} seed-and-offset measurements to {output}")


if __name__ == "__main__":
    main()
