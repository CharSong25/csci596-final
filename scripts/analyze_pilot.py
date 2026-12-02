"""Reproduce the preliminary global-temperature pilot using only stdlib."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
from statistics import fmean

ROOT = Path(__file__).resolve().parents[1]


def read_stdout(path):
    rows = []
    for number, line in enumerate(Path(path).read_text(encoding='utf-8-sig').splitlines(), 1):
        if not line.strip() or line.startswith('Execution time'):
            continue
        try:
            row = tuple(map(float, line.split()))
        except ValueError as exc:
            raise ValueError(f'Invalid data at line {number}') from exc
        if len(row) != 4 or not all(math.isfinite(x) for x in row):
            raise ValueError(f'Expected four finite values at line {number}')
        if rows and row[0] <= rows[-1][0]:
            raise ValueError('Simulation times must be strictly increasing')
        rows.append(row)
    if not rows:
        raise ValueError('No numerical records found')
    return rows


def analyze(rows, dt=0.005, start=5.0, end=25.0, intervals=(1, 5, 10, 25, 50, 100)):
    if not math.isfinite(dt) or dt <= 0 or start > end:
        raise ValueError('Require positive dt and start <= end')
    if any(not isinstance(s, int) or s < 1 for s in intervals):
        raise ValueError('Intervals must be positive integers')
    window = []
    for row in rows:
        step = round(row[0] / dt)
        if not math.isclose(row[0], step * dt, rel_tol=0, abs_tol=1e-7):
            raise ValueError('Time is not on the integration grid')
        if start - 1e-9 <= row[0] <= end + 1e-9:
            window.append((step, row[1]))
    if not window:
        raise ValueError('Empty analysis window')
    if any(b[0]-a[0] != 1 for a, b in zip(window, window[1:])):
        raise ValueError('Reference must contain every integration step')
    mean_ref = fmean(v for _, v in window)
    peak_ref = max(v for _, v in window)
    results = []
    for stride in intervals:
        values = [v for step, v in window if step % stride == 0]
        if not values:
            raise ValueError(f'No samples for interval {stride}')
        mean, peak = fmean(values), max(values)
        results.append({'interval_steps': stride, 'samples': len(values),
                        'sample_mean': mean, 'sample_peak': peak,
                        'mean_relative_error': abs(mean-mean_ref)/abs(mean_ref) if mean_ref else None,
                        'peak_relative_miss': (peak_ref-peak)/abs(peak_ref) if peak_ref else None})
    return {'quantity': 'global temperature; not per-atom kinetic energy',
            'dt': dt, 'window': [start, end], 'sampling_offset_steps': 0,
            'reference_samples': len(window), 'reference_mean': mean_ref,
            'reference_peak': peak_ref, 'results': results,
            'limitations': ['Single seed', 'Rounded stdout', 'Exploratory window; equilibrium not established',
                            'Sample count is not measured trajectory storage cost']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input', type=Path, default=ROOT/'examples/pilot/108_atoms_stdout.txt')
    parser.add_argument('--output-dir', type=Path, default=ROOT/'results')
    args = parser.parse_args()
    report = analyze(read_stdout(args.input))
    report['input_sha256'] = hashlib.sha256(args.input.read_bytes()).hexdigest()
    args.output_dir.mkdir(parents=True, exist_ok=True)
    (args.output_dir/'pilot_metrics.json').write_text(json.dumps(report, indent=2, allow_nan=False)+'\n', encoding='utf-8')
    with (args.output_dir/'pilot_metrics.csv').open('w', encoding='utf-8', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=list(report['results'][0]))
        writer.writeheader()
        writer.writerows(report['results'])
    for r in report['results']:
        print(f"s={r['interval_steps']:3d}: {r['samples']:4d} samples; mean deviation={100*r['mean_relative_error']:.3f}%; peak miss={100*r['peak_relative_miss']:.3f}%")
    print('Pilot only: global temperature, one seed; per-atom/VMD results are planned.')


if __name__ == '__main__':
    main()
