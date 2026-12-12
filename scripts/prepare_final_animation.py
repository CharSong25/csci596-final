"""Prepare VMD input from the recorded final-study reference trajectory."""
import argparse
import json

from final_analysis import ROOT, time_to_step
from run_final_study import sha256_file
from run_prototype import load_trajectory, prepare_animation


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--seed', type=int, default=13597)
    args = parser.parse_args()
    study = 'final_sampling_tradeoff_v1'
    run = ROOT / 'data/raw' / study / 'full' / f'main_seed_{args.seed}'
    reference = run / 'dense.bin'
    summary = json.loads((ROOT / 'results' / study / 'full/summary.json').read_text())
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
    render = ROOT / 'renders' / study
    prepare_animation(header, data, energy, start, render)
    path = render / 'animation.json'
    meta = json.loads(path.read_text())
    meta['reference_sha256'] = digest
    path.write_text(json.dumps(meta, indent=2) + '\n')
    print(f'Prepared {header["atoms"]} atoms and 60 display frames in {render}')


if __name__ == '__main__':
    main()
