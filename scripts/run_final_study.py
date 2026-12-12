"""Run the 256-atom study or its first main-run configuration."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import re
import shutil
import subprocess
import time
from itertools import groupby

import numpy as np

from final_analysis import ROOT, evaluate_condition, storage_metrics, study_cases
from run_prototype import load_trajectory, validate


def sha256_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def output_base(config, field, parent):
    path = (ROOT / config["outputs"][field]).resolve()
    root = (ROOT / parent).resolve()
    if path == root or not path.is_relative_to(root):
        raise ValueError(f"{field} must be a subdirectory of {parent}")
    return path


def measure_samples(case, reference_path, header, data, energy):
    indices = case["saved_steps"]
    if len(indices) == len(data):
        # The fully sampled schedule corresponds exactly to the reference file.
        sample_path = reference_path
        saved = energy
    else:
        stride = round(case["interval_time"] / case["dt"])
        offset = int(indices[0])
        sample_path = reference_path.with_name(f"stride_{stride}_offset_{offset}.bin")
        selected = data[indices]
        sample_header = dict(header, frames=len(indices))
        with sample_path.open("xb") as stream:
            stream.write(json.dumps(sample_header, sort_keys=True).encode("ascii") + b"\n")
            stream.write(selected.tobytes())
        observed_header, observed = load_trajectory(sample_path)
        if observed_header != sample_header or not np.array_equal(observed, selected):
            raise ValueError(f"Sample trajectory failed round-trip verification: {sample_path}")
        saved = observed[:, 4:].reshape(len(indices), header["atoms"], 7)[:, :, 6]

    metrics = evaluate_condition(energy, indices, saved, case["start_step"], case["end_step"])
    metrics.update(storage_metrics(reference_path.stat().st_size, sample_path.stat().st_size,
                                   len(indices)))
    return {
        "role": case["role"], "dt": case["dt"], "seed": case["seed"],
        "interval_time": case["interval_time"], "offset_time": case["offset_time"],
        "interval_steps": round(case["interval_time"] / case["dt"]),
        "offset_steps": int(indices[0]), "first_saved_step": int(indices[0]),
        "last_saved_step": int(indices[-1]), "sample_file": sample_path.name,
        **metrics,
    }


def run_reference(config, cases, exe, raw, results):
    first = cases[0]
    role, seed, dt, steps = (first[key] for key in ("role", "seed", "dt", "steps"))
    run_name = f"{role}_seed_{seed}"
    raw_run = raw / run_name
    raw_run.mkdir()
    path = raw_run / "dense.bin"
    control = " ".join(map(str, config["cells"])) + "\n" + "\n".join(map(str, [
        config["density"], config["initial_temperature"], dt, steps, 1,
    ])) + "\n"
    (results / f"{run_name}.in").write_text(control, encoding="ascii")
    started = time.perf_counter()
    process = subprocess.run([str(exe), str(seed), str(path)], input=control,
                             text=True, capture_output=True)
    md_seconds = time.perf_counter() - started
    if process.returncode:
        raise RuntimeError(f"{run_name}: exporter failed ({process.returncode}): {process.stderr.strip()}")

    header, data = load_trajectory(path)
    expected = {"atoms": config["atoms"], "frames": steps + 1, "seed": seed, "dt": dt,
                "density": config["density"], "initial_temperature": config["initial_temperature"],
                "atom_order": "fixed zero-based row index"}
    for key, value in expected.items():
        if header.get(key) != value:
            raise ValueError(f"{run_name}: exporter metadata mismatch for {key}")
    diagnostics = validate(header, data)
    states = data[:, 4:].reshape(header["frames"], header["atoms"], 7)
    initial_hash = hashlib.sha256(states[0, :, :6].tobytes()).hexdigest()
    energy = states[:, :, 6]
    window = data[first["start_step"]:first["end_step"] + 1]
    diagnostics.update({
        "initial_temperature": float(data[0, 1]),
        "window_temperature_min": float(window[:, 1].min()),
        "window_temperature_max": float(window[:, 1].max()),
        "window_temperature_mean": float(window[:, 1].mean()),
        "net_energy_change_per_atom": float(data[-1, 3] - data[0, 3]),
        "initial_positions_velocities_sha256": initial_hash,
    })
    np.savetxt(results / f"{run_name}_trace.csv", data[:, [0, 1, 3]], delimiter=",",
               header="time_LJ,temperature_LJ,total_energy_per_atom_LJ", comments="")

    rows = [measure_samples(case, path, header, data, energy) for case in cases]
    analysis_seconds = time.perf_counter() - started - md_seconds
    sizes = [file.stat().st_size for file in raw_run.iterdir()]
    print(f"{run_name}: {len(rows)} schedules, export {md_seconds:.2f}s, "
          f"validation and analysis {analysis_seconds:.2f}s, "
          f"raw files {sum(sizes) / 1024**2:.2f} MiB", flush=True)
    return rows, {
        "role": role, "seed": seed, "header": header, "diagnostics": diagnostics,
        "reference_sha256": sha256_file(path), "reference_bytes": path.stat().st_size,
        "total_raw_bytes": sum(sizes), "raw_file_count": len(sizes),
        "simulation_and_dense_export_seconds": md_seconds,
        "validation_analysis_and_sample_io_seconds": analysis_seconds,
    }


def group_key(case):
    return case["role"], case["seed"]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/final_study.json")
    parser.add_argument("--exe", type=Path, default=ROOT / "build/md_export.exe")
    parser.add_argument("--mode", choices=("smoke", "full"), default="smoke")
    parser.add_argument("--run-label", help="fresh output directory name (defaults to mode)")
    args = parser.parse_args()
    label = args.run_label or args.mode
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", label):
        parser.error("invalid run label")
    exe = args.exe.resolve(strict=True)
    config = json.loads(args.config.read_text(encoding="utf-8"))
    cases = study_cases(config)
    if any(not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", case["role"]) for case in cases):
        parser.error("invalid reference run role")
    if args.mode == "smoke":
        cases = [case for case in cases
                 if case["role"] == "main" and case["seed"] == config["seeds"][0]]
        if not cases:
            parser.error("smoke run needs a main timestep")

    raw = output_base(config, "raw_directory", "data/raw") / label
    results = output_base(config, "results_directory", "results") / label
    if raw.exists() or results.exists():
        parser.error("output label already used; choose a fresh --run-label")
    raw.parent.mkdir(parents=True, exist_ok=True)
    groups = [list(group) for _, group in groupby(sorted(cases, key=group_key), key=group_key)]
    bytes_per_frame = (4 + 7 * config["atoms"]) * 8
    required_payload_bytes = sum(
        bytes_per_frame * (group[0]["steps"] + 1 + sum(
            len(case["saved_steps"]) for case in group
            if len(case["saved_steps"]) < case["steps"] + 1))
        for group in groups
    )
    free_bytes = shutil.disk_usage(raw.parent).free
    if free_bytes < required_payload_bytes:
        parser.error("insufficient free disk space for the trajectory payloads")
    raw.mkdir()
    results.mkdir(parents=True)
    print(f"{args.mode}: {len(groups)} reference runs, {len(cases)} sampling conditions, "
          f"{required_payload_bytes / 1024**2:.2f} MiB planned trajectory payload", flush=True)

    source_paths = ["src/md_export.c", "src/baseline/md.c", "src/baseline/md.h",
                    "scripts/run_final_study.py", "scripts/final_analysis.py",
                    "scripts/run_prototype.py", "scripts/build_export.ps1"]
    source_hashes = {name: sha256_file(ROOT / name) for name in source_paths}
    exe_hash = sha256_file(exe)
    rows, references, initial_states = [], [], {}
    for group in groups:
        metrics, reference = run_reference(config, group, exe, raw, results)
        seed = reference["seed"]
        state_hash = reference["diagnostics"]["initial_positions_velocities_sha256"]
        if initial_states.setdefault(seed, state_hash) != state_hash:
            raise ValueError(f"Initial positions/velocities differ across timesteps for seed {seed}")
        rows.extend(metrics)
        references.append(reference)

    flat = []
    for row in rows:
        fields = {key: value for key, value in row.items() if key != "reconstruction"}
        for method, error in row["reconstruction"].items():
            flat.append({**fields, "method": method, **error})
    with (results / "metrics.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(flat[0]))
        writer.writeheader()
        writer.writerows(flat)
    summary = {
        "status": "PASS", "mode": args.mode, "config": config,
        "sampling_conditions": len(rows), "method_condition_evaluations": len(flat),
        "references": references, "metrics": rows,
        "matched_initial_state_check": "PASS" if len(references) > len(initial_states) else "not exercised",
        "planned_trajectory_payload_bytes": required_payload_bytes, "disk_free_before_run_bytes": free_bytes,
        "environment": {"platform": platform.platform(), "python": platform.python_version(),
                        "numpy": np.__version__},
        "source_sha256": source_hashes, "exporter_sha256": exe_hash,
    }
    with (results / "summary.json").open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(summary, indent=2, allow_nan=False) + "\n")
    print(f"PASS: {results / 'summary.json'}", flush=True)


if __name__ == "__main__":
    main()
