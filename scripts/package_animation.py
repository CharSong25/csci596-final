"""Audit VMD-imported states and assemble genuine rendered panels with labels."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from prepare_final_animation import DEFAULT_RUN_LABEL, FINAL_STUDY, final_render_folder, parse_run_label
from run_prototype import load_trajectory
from run_final_study import sha256_file

ROOT=Path(__file__).resolve().parents[1]


def animation_paths(final, seed, run_label=DEFAULT_RUN_LABEL):
    if final:
        assets = (ROOT/'assets'/FINAL_STUDY if run_label == DEFAULT_RUN_LABEL
                  else ROOT/'build'/FINAL_STUDY/run_label/'animation')
        return (ROOT/'data/raw'/FINAL_STUDY/run_label/f'main_seed_{seed}'/'dense.bin',
                assets, ROOT/'results'/FINAL_STUDY/run_label/'animation_validation.json')
    return (ROOT/f'data/raw/prototype/seed_{seed}.bin',
            ROOT/'assets', ROOT/'results/prototype/animation_validation.json')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--ffmpeg',type=Path,required=True)
    parser.add_argument('--final', action='store_true', help='package the 256-atom final render')
    parser.add_argument('--run-label', type=parse_run_label, help='label used to prepare the final animation')
    args=parser.parse_args()
    if args.run_label is not None and not args.final:
        parser.error('--run-label requires --final')
    run_label = args.run_label or DEFAULT_RUN_LABEL
    folder = final_render_folder(run_label) if args.final else ROOT/'renders/prototype'
    meta=json.loads((folder/'animation.json').read_text())
    if args.final and meta.get('run_label', DEFAULT_RUN_LABEL) != run_label:
        raise ValueError('Prepared animation run label does not match --run-label')
    input_path, assets, report_path = animation_paths(args.final, meta['seed'], run_label)
    source_hash = sha256_file(input_path)
    if args.final and source_hash != meta['reference_sha256']:
        raise ValueError('Final trajectory differs from the prepared animation source')
    header,data=load_trajectory(input_path)
    states=data[:,4:].reshape(header['frames'],header['atoms'],7)
    actual=np.loadtxt(folder/'vmd_audit.csv',delimiter=',',skiprows=1)
    assert actual.shape==(3*60*header['atoms'],7)
    position_error=0.; energy_error=0.
    for stride in [1,10,100]:
        for frame,step in enumerate(meta['snapshot_steps'][str(stride)]):
            block=actual[(actual[:,0]==stride)&(actual[:,1]==frame)]
            assert np.array_equal(block[:,2],np.arange(header['atoms']))
            position_error=max(position_error,float(np.max(np.abs(block[:,3:6]-states[step,:,:3]*3.4))))
            energy_error=max(energy_error,float(np.max(np.abs(block[:,6]-states[step,:,6]))))
    assert position_error<1e-5 and energy_error<1e-5
    assets.mkdir(parents=True, exist_ok=True)
    frames=folder/'composite'; frames.mkdir(exist_ok=True)
    font_path=Path('C:/Windows/Fonts/arial.ttf')
    regular=ImageFont.truetype(str(font_path),18) if font_path.exists() else ImageFont.load_default()
    small=ImageFont.truetype(str(font_path),15) if font_path.exists() else ImageFont.load_default()
    images=[]
    for i,step in enumerate(meta['display_steps']):
        image=Image.new('RGB',(1200,540),'white'); draw=ImageDraw.Draw(image)
        draw.text((20,8),f'Same simulation, different saved snapshots | reference time = {step*meta["dt"]:.3f} LJ',fill='#172b4d',font=regular)
        for panel,stride in enumerate([1,10,100]):
            x=panel*400
            draw.text((x+18,43),f'Output every {stride} step'+('s' if stride!=1 else ''),fill='#172b4d',font=regular)
            render=Image.open(folder/f's{stride}_{i:03d}.tga').convert('RGB')
            assert render.size==(400,400)
            image.paste(render,(x,75))
            source_step=meta['snapshot_steps'][str(stride)][i]
            draw.text((x+18,482),f'Snapshot time: {source_step*meta["dt"]:.3f} LJ',fill='#334155',font=small)
            if panel: draw.line((x,42,x,503),fill='#cbd5e1',width=1)
        draw.text((20,515),f'Kinetic energy: blue = 0, red = {meta["color_range"][1]:.3f} LJ | {meta["atoms"]} atoms | seed {meta["seed"]} | zero-order hold',fill='#334155',font=small)
        image.save(frames/f'frame_{i:03d}.png')
        images.append(image)
    images[37].save(assets/'comparison_poster.png')
    images[0].save(assets/'sampling_comparison.gif',save_all=True,append_images=images[1:],duration=100,loop=0,optimize=False)
    subprocess.run([str(args.ffmpeg),'-y','-loglevel','error','-framerate','10','-i',str(frames/'frame_%03d.png'),'-c:v','libx264','-pix_fmt','yuv420p','-crf','20',str(assets/'sampling_comparison.mp4')],check=True)
    subprocess.run([str(args.ffmpeg),'-v','error','-i',str(assets/'sampling_comparison.mp4'),'-f','null','-'],check=True,capture_output=True)
    with Image.open(assets/'sampling_comparison.gif') as gif:
        assert gif.n_frames==60
        for frame in range(gif.n_frames):
            gif.seek(frame)
            gif.load()
    report={'status':'PASS','vmd_atom_frame_states_checked':len(actual),'max_position_error_angstrom':position_error,
            'max_user_energy_error_LJ':energy_error,'display_frames':60,'fps':10,'duration_seconds':6,
            'renderer':'VMD 1.9.3 TachyonInternal, 400x400 per panel',
            'geometry':'All scientific panels are unchanged VMD renders; composition adds labels and dividers only',
            'decode_check':'FFmpeg decoded complete MP4 without errors',
            'sha256':{name:hashlib.sha256((assets/name).read_bytes()).hexdigest() for name in ['sampling_comparison.gif','sampling_comparison.mp4','comparison_poster.png']}}
    if args.final:
        report.update({
            'run_label': run_label,
            'atoms': header['atoms'], 'seed': header['seed'], 'dt': header['dt'],
            'reference_sha256': source_hash,
            'display_steps': meta['display_steps'], 'snapshot_steps': meta['snapshot_steps'],
            'color_range_LJ': meta['color_range'],
        })
    report_path.write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,indent=2))


if __name__=='__main__':
    main()
