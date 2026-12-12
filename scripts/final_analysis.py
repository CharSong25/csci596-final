"""Final-study schedules and per-atom energy metrics (no simulation side effects).

Run with --check-config to inspect the planned matrix without running MD.
All metric fractions are dimensionless; RMSE uses the input LJ energy units.
"""
import argparse
import json
import math
from numbers import Integral
from pathlib import Path

import numpy as np


METHODS = ("previous_value_hold", "linear_energy_interpolation")
ROOT = Path(__file__).resolve().parents[1]


def time_to_step(value, dt, label="time"):
    """Require alignment; rounding is only allowed for floating-point noise."""
    if not math.isfinite(dt) or dt <= 0:
        raise ValueError("Timestep must be finite and positive")
    if not math.isfinite(value) or value < 0:
        raise ValueError(f"{label} must be finite and nonnegative")
    ratio = value / dt
    step = round(ratio)
    if not math.isclose(ratio, step, rel_tol=0.0, abs_tol=1e-8):
        raise ValueError(f"{label} is not aligned to the integration timestep")
    return step


def _integer(value, label):
    if isinstance(value, bool) or not isinstance(value, Integral):
        raise ValueError(f"{label} must be an integer")
    return int(value)


def _steps(values, label):
    result = np.asarray(values)
    if result.ndim != 1 or result.size == 0 or result.dtype.kind not in "iu":
        raise ValueError(f"{label} must be a nonempty integer vector")
    if np.any(result < 0) or np.any(result > np.iinfo(np.int64).max):
        raise ValueError(f"{label} contains invalid step indices")
    result = result.astype(np.int64, copy=False)
    if np.any(np.diff(result) <= 0):
        raise ValueError(f"{label} must be strictly increasing")
    return result


def _energy(values, label):
    result = np.asarray(values, dtype=np.float64)
    if result.ndim != 2 or min(result.shape) == 0:
        raise ValueError(f"{label} must have shape (frames, atoms)")
    if not np.isfinite(result).all() or np.any(result < 0):
        raise ValueError(f"{label} must contain finite nonnegative energies")
    return result


def schedule_indices(dt, steps, interval_time, offset_time):
    steps = _integer(steps, "steps")
    stride = time_to_step(interval_time, dt, "output interval")
    offset = time_to_step(offset_time, dt, "output offset")
    if steps < 1 or stride < 1 or not 0 <= offset < stride:
        raise ValueError("Invalid schedule: require steps > 0 and 0 <= offset < stride")
    indices = np.arange(offset, steps + 1, stride, dtype=np.int64)
    if not len(indices):
        raise ValueError("Schedule contains no saved frames")
    return indices


def reconstruct(saved_steps, saved_energy, target_steps, method):
    """Reconstruct only from saved values. No reference-data fallback/extrapolation.

    Both methods require common bracketing support for fair offline comparison.
    Linear interpolation acts directly on each atom's energy, not its velocity.
    """
    if method not in METHODS:
        raise ValueError(f"Unknown reconstruction method: {method}")
    saved_steps = _steps(saved_steps, "saved_steps")
    target_steps = _steps(target_steps, "target_steps")
    values = _energy(saved_energy, "saved_energy")
    if len(saved_steps) != len(values):
        raise ValueError("Saved step and energy frame counts differ")
    if target_steps[0] < saved_steps[0] or target_steps[-1] > saved_steps[-1]:
        raise ValueError("Missing bracketing snapshots; extrapolation is forbidden")
    left = np.searchsorted(saved_steps, target_steps, side="right") - 1
    if method == "previous_value_hold":
        return values[left].copy()
    # At exact saved times, reuse the recorded value without arithmetic changes.
    right = np.minimum(left + 1, len(saved_steps) - 1)
    exact = target_steps == saved_steps[left]
    output = values[left].copy()
    between = ~exact
    alpha = ((target_steps[between] - saved_steps[left[between]]) /
             (saved_steps[right[between]] - saved_steps[left[between]]))
    output[between] = ((1.0 - alpha[:, None]) * values[left[between]] +
                       alpha[:, None] * values[right[between]])
    return output


def evaluate_condition(reference_energy, saved_steps, saved_energy, start_step, end_step):
    """Return shared sampling metrics plus separate reconstruction metrics.

    The saved array is supplied separately, as it will be read from a sparse
    file. The dense array is used only for scoring and integrity validation.
    """
    reference = _energy(reference_energy, "reference_energy")
    saved_steps = _steps(saved_steps, "saved_steps")
    saved = _energy(saved_energy, "saved_energy")
    start = _integer(start_step, "start_step")
    end = _integer(end_step, "end_step")
    if not 0 <= start <= end < len(reference):
        raise ValueError("Analysis window is outside the reference")
    if saved_steps[-1] >= len(reference):
        raise ValueError("Saved step is outside the reference")
    if saved.shape != (len(saved_steps), reference.shape[1]):
        raise ValueError("Saved energy shape does not match frame/atom counts")
    if not np.array_equal(saved, reference[saved_steps]):
        raise ValueError("Saved energies differ from the corresponding reference samples")
    selected = (saved_steps >= start) & (saved_steps <= end)
    if not selected.any():
        raise ValueError("No saved samples inside the analysis window")
    target_steps = np.arange(start, end + 1, dtype=np.int64)
    truth = reference[start:end + 1]
    samples = saved[selected]
    peaks = truth.max(axis=0)
    if np.any(peaks <= 0):
        raise ValueError("Relative peak metrics require positive reference peaks for every atom")
    shortfall = (peaks - samples.max(axis=0)) / peaks
    mean = float(truth.mean())
    std = float(truth.std(ddof=0))
    result = {
        "reference_mean_energy_LJ": mean,
        "sample_mean_energy_LJ": float(samples.mean()),
        "reference_std_energy_LJ": std,
        "sample_mean_relative_error": abs(float(samples.mean()) - mean) / abs(mean) if mean else None,
        "peak_shortfall_median": float(np.median(shortfall)),
        "peak_shortfall_p90": float(np.percentile(shortfall, 90, method="linear")),
        "window_saved_frames": int(selected.sum()),
        "window_reference_frames": len(truth),
        "saved_frames": len(saved),
        "atoms": reference.shape[1],
        "reconstruction": {},
    }
    for method in METHODS:
        estimate = reconstruct(saved_steps, saved, target_steps, method)
        rmse = float(np.sqrt(np.mean((estimate - truth) ** 2)))
        result["reconstruction"][method] = {
            "rmse_LJ": rmse,
            "nrmse_reference_std": rmse / std if std else 0.0 if rmse == 0 else None,
        }
    return result


def storage_metrics(reference_bytes, sampled_bytes, saved_frames):
    """Actual complete-file sizes, including headers and boundary support."""
    reference_bytes = _integer(reference_bytes, "reference_bytes")
    sampled_bytes = _integer(sampled_bytes, "sampled_bytes")
    saved_frames = _integer(saved_frames, "saved_frames")
    if min(reference_bytes, sampled_bytes, saved_frames) <= 0:
        raise ValueError("File sizes and saved frame count must be positive")
    return {
        "reference_bytes": reference_bytes,
        "sampled_bytes": sampled_bytes,
        "saved_frames": saved_frames,
        "storage_saved_fraction": 1.0 - sampled_bytes / reference_bytes,
    }


def study_cases(config):
    """Validate the study design and expand it without running simulations."""
    if config.get("schema_version") != 1:
        raise ValueError("Unsupported final-study schema")
    if config["units"] != "reduced_LJ" or config["trajectory_start_time"] != 0:
        raise ValueError("Require reduced LJ units and reference start time zero")
    cells = [_integer(n, "cell count") for n in config["cells"]]
    if len(cells) != 3 or min(cells) < 1 or 4 * math.prod(cells) != config["atoms"]:
        raise ValueError("FCC cell counts do not match atom count")
    for name in ("density", "initial_temperature"):
        if not math.isfinite(config[name]) or config[name] <= 0:
            raise ValueError(f"{name} must be finite and positive")
    seeds = config["seeds"]
    if not seeds or len(seeds) != len(set(seeds)):
        raise ValueError("Require distinct seeds")
    for seed in seeds:
        if not 1 <= _integer(seed, "seed") < 2147483647:
            raise ValueError("Seed outside course RNG range")
    if tuple(config["reconstruction"]["methods"]) != METHODS:
        raise ValueError("Require the matched hold/interpolation pair")
    if (config["reconstruction"]["quantity"] != "per_atom_kinetic_energy" or
            config["reconstruction"]["extrapolation"] != "forbidden"):
        raise ValueError("Require energy reconstruction without extrapolation")
    if config["metrics"]["scientific_acceptance_thresholds"] is not None:
        raise ValueError("This protocol does not prescribe scientific pass/fail thresholds")
    roles = [run["role"] for run in config["reference_runs"]]
    if not roles or len(roles) != len(set(roles)):
        raise ValueError("Require distinct reference run roles")
    cases = []
    for run in config["reference_runs"]:
        dt = run["dt"]
        steps = _integer(run["steps"], "steps")
        if time_to_step(config["trajectory_end_time"], dt, "recording end") != steps:
            raise ValueError("Step count does not match recording duration")
        start = time_to_step(config["analysis_window"]["start_time"], dt, "window start")
        end = time_to_step(config["analysis_window"]["end_time"], dt, "window end")
        if not 0 <= start <= end <= steps:
            raise ValueError("Invalid analysis window")
        schedules = set()
        for schedule in config["sampling_schedules"]:
            for offset in schedule["offset_times"]:
                interval = schedule["interval_time"]
                key = (interval, offset)
                if key in schedules:
                    raise ValueError("Duplicate sampling schedule")
                schedules.add(key)
                indices = schedule_indices(dt, steps, interval, offset)
                if indices[0] > start or indices[-1] < end:
                    raise ValueError("Schedule lacks analysis-window bracketing snapshots")
                if not np.any((indices >= start) & (indices <= end)):
                    raise ValueError("No scheduled samples in analysis window")
                for seed in seeds:
                    cases.append({"role": run["role"], "dt": dt, "steps": steps,
                                  "seed": seed, "interval_time": interval,
                                  "offset_time": offset, "start_step": start,
                                  "end_step": end, "saved_steps": indices})
        if not schedules:
            raise ValueError("Require at least one sampling schedule")
    return cases


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/final_study.json")
    parser.add_argument("--check-config", action="store_true", required=True,
                        help="validate schedules and show counts; do not run MD")
    args = parser.parse_args()
    config = json.loads(args.config.read_text(encoding="utf-8"))
    cases = study_cases(config)
    print(json.dumps({"status": "PASS", "study_id": config["study_id"],
                      "reference_runs": len(config["reference_runs"]) * len(config["seeds"]),
                      "sampling_conditions": len(cases),
                      "method_condition_evaluations": len(cases) * len(METHODS),
                      "simulation_started": False}, indent=2))


if __name__ == "__main__":
    main()
