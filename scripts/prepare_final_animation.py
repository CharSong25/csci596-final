"""Prepare VMD input from the recorded final-study reference trajectory."""
import argparse
import json
import re

from final_analysis import ROOT, time_to_step
from run_final_study import sha256_file
from run_prototype import load_trajectory, prepare_animation


FINAL_STUDY = 'final_sampling_tradeoff_v1'
DEFAULT_RUN_LABEL = 'full'


def parse_run_label(value):
    if not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_-]*', value):
        raise argparse.ArgumentTypeError('Invalid run label')
    return value


def final_render_folder(run_label):
    folder = ROOT / 'renders' / FINAL_STUDY
    return folder if run_label == DEFAULT_RUN_LABEL else folder / run_label


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=13597)
    parser.add_argument('--run-label', type=parse_run_label, default=DEFAULT_RUN_LABEL,
                        help='label passed to run_final_study.py (default: full)')
    args = parser.parse_args()
    run = ROOT / 'data/raw' / FINAL_STUDY / args.run_label / f'main_seed_{args.seed}'
    reference = run / 'dense.bin'
    summary_path = ROOT / 'results' / FINAL_STUDY / args.run_label / 'summary.json'
    if not summary_path.is_file() or not reference.is_file():
        parser.error(f'Run the full study with --run-label {args.run_label} to generate its summary and trajectory')
    summary = json.loads(summary_path.read_text(encoding='utf-8'))
    expected = next((entry for entry in summary['references']
                     if entry['role'] == 'main' and entry['seed'] == args.seed), None)
    if summary['status'] != 'PASS' or expected is None:
        raise ValueError('The completed main study must contain the requested seed')
    digest = sha256_file(reference)
    if digest != expected['reference_sha256']:
        raise ValueError('Dense trajectory does not match the final experiment record')
    header, data = load_trajectory(reference)
    energy = data[:, 4:].reshape(header['frames'], header['atoms'], 7)[:, :, 6]
    start = time_to_step(summary['config']['analysis_window']['start_time'], header['dt'])
    render = final_render_folder(args.run_label)
    prepare_animation(header, data, energy, start, render)
    path = render / 'animation.json'
    meta = json.loads(path.read_text())
    meta['reference_sha256'] = digest
    meta['run_label'] = args.run_label
    path.write_text(json.dumps(meta, indent=2) + '\n')
    print(f'Prepared {header["atoms"]} atoms and 60 display frames in {render}')


if __name__ == '__main__':
    main()
