"""Run and validate the presentation prototype, using the course MD exporter."""
import argparse
import csv
import hashlib
import json
from pathlib import Path
import platform
import os
import subprocess
import time
from statistics import median
import numpy as np

ROOT = Path(__file__).resolve().parents[1]


def load_trajectory(path):
    with Path(path).open('rb') as stream:
        header = json.loads(stream.readline())
        offset = stream.tell()
    if header.get('format') != 'mdts_f64_le_v1':
        raise ValueError('Unsupported trajectory format')
    shape = (header['frames'], 4 + 7*header['atoms'])
    if Path(path).stat().st_size != offset + int(np.prod(shape))*8:
        raise ValueError('Trajectory payload length mismatch')
    data = np.memmap(path, dtype='<f8', mode='r', offset=offset, shape=shape)
    if not np.isfinite(data).all():
        raise ValueError('Nonfinite trajectory')
    return header, data


def validate(header, data):
    atoms = data[:, 4:].reshape(header['frames'], header['atoms'], 7)
    velocities = atoms[:, :, 3:6]
    energy = atoms[:, :, 6]
    recomputed = 0.5*np.sum(velocities**2, axis=2)
    residual = float(np.max(np.abs(recomputed-energy)))
    np.testing.assert_allclose(energy, recomputed, atol=1e-12, rtol=1e-12)
    np.testing.assert_allclose(data[:, 0], np.arange(header['frames'])*header['dt'], atol=1e-12)
    np.testing.assert_allclose(data[:, 1], (2/3)*energy.mean(axis=1), atol=1e-12)
    np.testing.assert_allclose(data[:, 3], energy.mean(axis=1)+data[:, 2], atol=1e-12)
    box = np.asarray(header['box'])
    if np.any(atoms[:, :, :3] < -1e-10) or np.any(atoms[:, :, :3] > box+1e-10):
        raise ValueError('Position outside periodic box')
    momentum = float(np.max(np.linalg.norm(velocities.sum(axis=1), axis=1)))
    if momentum > 1e-8:
        raise ValueError('Unexpected center-of-mass momentum')
    drift = float(np.max(np.abs(data[:, 3]-data[0, 3])))
    if drift > 0.01:
        raise ValueError('Energy change exceeds prototype guard (0.01 LJ/atom)')
    return {'kinetic_energy_max_residual': residual, 'maximum_total_momentum': momentum,
            'max_energy_change_per_atom': drift, 'checked_frames': header['frames'],
            'checked_atom_states': header['frames']*header['atoms']}


def evaluate(energy, start, stride, offset):
    times = np.arange(start, len(energy))
    held = ((times-offset)//stride)*stride+offset
    if held.min() < 0:
        raise ValueError('No preceding snapshot for common window')
    sample_steps = times[(times-offset) % stride == 0]
    if not len(sample_steps):
        raise ValueError('No samples in window')
    reference = energy[times]
    rmse = float(np.sqrt(np.mean((reference-energy[held])**2)))
    scale = float(reference.std())
    peaks = reference.max(axis=0)
    if np.any(peaks <= 0):
        raise ValueError('Peak normalization requires positive reference peak')
    missed = (peaks-energy[sample_steps].max(axis=0))/peaks
    mean = float(reference.mean())
    return {'nrmse': rmse/scale if scale else 0.0 if rmse == 0 else None,
            'peak_miss_median': float(np.median(missed)), 'peak_miss_p90': float(np.percentile(missed,90)),
            'mean_relative_error': abs(float(energy[sample_steps].mean())-mean)/abs(mean) if mean else None,
            'window_samples': len(sample_steps)}


def export_sample(path, header, data, indices):
    info = dict(header, frames=len(indices))
    payload = json.dumps(info, sort_keys=True).encode()+b'\n'
    block = np.asarray(data[indices], dtype='<f8').tobytes()
    writes, reads = [], []
    for _ in range(3):
        t = time.perf_counter()
        with path.open('wb') as out:
            out.write(payload); out.write(block)
        writes.append(time.perf_counter()-t)
        t = time.perf_counter(); raw = path.read_bytes(); reads.append(time.perf_counter()-t)
        if len(raw) != len(payload)+len(block):
            raise ValueError('Sample file incomplete')
    return {'file_bytes': path.stat().st_size, 'write_seconds_median': median(writes),
            'read_seconds_median': median(reads), 'saved_frames': len(indices)}


def plot_results(rows, energy, dt, start, assets):
    os.environ.setdefault('MPLCONFIGDIR', str(ROOT/'build/mpl-cache'))
    import matplotlib
    matplotlib.use('Agg')
    from matplotlib import pyplot as plt
    plt.rcParams.update({'font.size':10,'axes.spines.top':False,'axes.spines.right':False})
    strides = sorted(set(r['interval_steps'] for r in rows))
    fig, axes = plt.subplots(1,3,figsize=(12,3.8),layout='constrained')
    for ax,key,label,factor in zip(axes,['nrmse','peak_miss_p90','mean_relative_error'],
                                  ['Normalized time-series RMSE','90th-percentile peak miss (%)','Mean energy deviation (%)'],[1,100,100]):
        for seed in sorted(set(r['seed'] for r in rows)):
            averages=[np.mean([r[key] for r in rows if r['seed']==seed and r['interval_steps']==s])*factor for s in strides]
            ax.plot(strides,averages,'o-',label=f'Seed {seed}',lw=1.5,ms=4)
        ax.set(xscale='log',xlabel='Output interval (integration steps)',ylabel=label)
        ax.grid(alpha=.2)
    axes[0].legend(fontsize=8)
    fig.suptitle(f'Per-atom kinetic energy: {energy.shape[1]} atoms, 3 seeds; offset-averaged results',fontsize=12)
    fig.savefig(assets/'sampling_accuracy.png',dpi=180); plt.close(fig)
    fig,ax=plt.subplots(figsize=(7,4),layout='constrained')
    for s in strides:
        group=[r for r in rows if r['interval_steps']==s]
        ax.scatter(np.mean([r['file_bytes'] for r in group])/1024**2,np.mean([r['nrmse'] for r in group]),s=65,label=f's={s}')
    ax.set(xscale='log',xlabel='Actual sampled file size (MiB)',ylabel='Normalized time-series RMSE',title='Measured storage versus information loss')
    ax.grid(alpha=.2); ax.legend(ncol=2); fig.savefig(assets/'storage_tradeoff.png',dpi=180); plt.close(fig)
    fig,ax=plt.subplots(figsize=(9,3.6),layout='constrained')
    steps=np.arange(start,min(start+401,len(energy)))
    for s in [1,10,100]:
        indices=steps//s*s
        ax.plot(steps*dt,energy[indices,0],label=f's={s}',lw=1.2,alpha=.85,drawstyle='default' if s==1 else 'steps-post')
    ax.set(xlabel='Simulation time (reduced LJ)',ylabel='Kinetic energy (reduced LJ)',title='Atom 0: the same dynamics viewed through three output intervals')
    ax.legend(); ax.grid(alpha=.2); fig.savefig(assets/'atom_energy_trace.png',dpi=180); plt.close(fig)


def prepare_animation(header,data,energy,start,folder):
    folder.mkdir(parents=True,exist_ok=True)
    display=np.rint(np.linspace(start,min(start+400,len(data)-1),60)).astype(int)
    states=data[:,4:].reshape(header['frames'],header['atoms'],7)
    maximum=float(energy[display.min():display.max()+1].max())
    selected={}
    for stride in [1,10,100]:
        indices=display//stride*stride
        selected[str(stride)]=indices.tolist()
        with (folder/f's{stride}.xyz').open('w') as xyz, (folder/f's{stride}.energy').open('w') as scalar:
            for idx in indices:
                xyz.write(f'{header["atoms"]}\nstep={idx}; coordinates in angstrom (sigma=3.4)\n')
                for pos in states[idx,:,:3]*3.4:
                    xyz.write('Ar '+' '.join(f'{x:.10f}' for x in pos)+'\n')
                scalar.write(' '.join(f'{x:.17g}' for x in energy[idx])+'\n')
    meta={'seed':header['seed'],'atoms':header['atoms'],'display_steps':display.tolist(),'dt':header['dt'],
          'snapshot_steps':selected,'color_range':[0,maximum],'box_angstrom':(np.array(header['box'])*3.4).tolist(),
          'note':'Zero-order hold, same display grid and fixed camera/color range; no interpolated dynamics'}
    (folder/'animation.json').write_text(json.dumps(meta,indent=2)+'\n')


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--exe',type=Path,default=ROOT/'build/md_export.exe')
    parser.add_argument('--config',type=Path,default=ROOT/'configs/prototype.json')
    args=parser.parse_args()
    cfg=json.loads(args.config.read_text())
    raw=ROOT/'data/raw/prototype'; raw.mkdir(parents=True,exist_ok=True)
    out=ROOT/'results/prototype'; out.mkdir(parents=True,exist_ok=True)
    assets=ROOT/'assets'; assets.mkdir(exist_ok=True)
    control=' '.join(map(str,cfg['cells']))+'\n'+ '\n'.join(map(str,[cfg['density'],cfg['initial_temperature'],cfg['dt'],cfg['steps'],1]))+'\n'
    rows=[]; validation={}; first=None; hashes={}
    for seed in cfg['seeds']:
        path=raw/f'seed_{seed}.bin'
        run=subprocess.run([str(args.exe.resolve()),str(seed),str(path)],input=control,text=True,capture_output=True,check=True)
        print(run.stdout.strip(),flush=True)
        header,data=load_trajectory(path)
        validation[str(seed)]=validate(header,data)
        hashes[str(seed)]=hashlib.sha256(path.read_bytes()).hexdigest()
        energy=data[:,4:].reshape(header['frames'],header['atoms'],7)[:,:,6]
        for stride in cfg['intervals']:
            for offset in sorted({0,stride//2,stride-1}):
                metrics=evaluate(energy,cfg['analysis_start_step'],stride,offset)
                indices=np.arange(offset,len(data),stride)
                cost=export_sample(raw/f's{seed}_i{stride}_o{offset}.bin',header,data,indices)
                rows.append(dict(seed=seed,interval_steps=stride,offset_steps=offset,**metrics,**cost))
        if first is None or seed==13597:
            first=(header,np.array(data),np.array(energy))
        if seed==13597 and header['atoms']==108 and header['frames']==5001 and cfg['dt']==0.005 and cfg['density']==0.8 and cfg['initial_temperature']==1.0:
            baseline=ROOT/'examples/pilot/108_atoms_stdout.txt'
            reference=np.array([list(map(float,line.split())) for line in baseline.read_text().splitlines() if len(line.split())==4])
            delta=float(np.max(np.abs(data[1:,:4]-reference)))
            if delta > 5.1e-7: raise ValueError('Exporter changed course baseline statistics')
            validation[str(seed)]['max_baseline_stdout_difference']=delta
    with (out/'metrics.csv').open('w',newline='') as stream:
        writer=csv.DictWriter(stream,fieldnames=list(rows[0])); writer.writeheader(); writer.writerows(rows)
    report={'config':cfg,'conditions':len(rows),'validation':validation,'raw_sha256':hashes,
            'environment':{'python':platform.python_version(),'numpy':np.__version__},
            'timing_note':'Local repeated buffered writes and reads; median of 3, includes OS cache; no fsync or force-kernel speedup claim',
            'status':'Presentation prototype; 108 atoms, not the planned 256-atom final study', 'metrics':rows}
    (out/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False)+'\n')
    plot_results(rows,first[2],first[0]['dt'],cfg['analysis_start_step'],assets)
    prepare_animation(*first,cfg['analysis_start_step'],ROOT/'renders/prototype')
    print(f'Completed {len(rows)} conditions with actual per-atom data and measured file sizes.',flush=True)


if __name__=='__main__':
    main()
