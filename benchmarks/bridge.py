"""Measure Blender straight alpha through both the Chromium and timeline routes."""
import os, tempfile, subprocess, shutil, sys
from pathlib import Path
import numpy as np
from PIL import Image
from editor import ff, save, render
from composite import layer
from readiness import find_browser

browser = os.environ.get('GRAPHY_BROWSER') or find_browser()
if not browser:
    raise SystemExit('Missing Chromium/Chrome. Set GRAPHY_BROWSER or install chromium.')

with tempfile.TemporaryDirectory() as tmp:
    p = Path(tmp)
    stage = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else p / 'stage'
    if len(sys.argv) == 1:
        subprocess.run(['./studio', 'stage', 'motion/stage.json', stage], check=True)
    public = p / 'public'
    public.mkdir()
    for f in stage.glob('frame*.png'):
        shutil.copyfile(f, public / f.name)
    proc = subprocess.run([
        './studio', 'remotion', 'render', 'benchmarks/stagebridge.jsx', 'Bridge', p / 'browser',
        '--sequence', '--image-format=png', f'--public-dir={public}',
        f'--browser-executable={browser}', '--concurrency=2',
    ], capture_output=True, text=True)
    if proc.returncode:
        raise SystemExit((proc.stdout + proc.stderr)[-1100:])
    files = sorted((p / 'browser').glob('*.png'), key=lambda f: int(f.stem.split('-')[-1]))
    assert len(files) == 10
    ff('-f', 'lavfi', '-i', "color=black:s=320x180:r=30:d=1,drawbox=c=white:t=fill:enable='gte(n,5)'", '-f', 'lavfi', '-i', 'sine=f=330:d=1', '-c:v', 'libx264', '-c:a', 'aac', p / 'base.mp4')
    save(p / 'edit.json', dict(size=[320, 180], fps=30, shots=[dict(src='base.mp4', seconds=1)]))
    save(p / 'place.json', dict(width=1, seconds=10 / 30, keys=[[0, .5, .5, 0]]))
    layer(p / 'edit.json', p / 'pass.json', 1, stage / 'pass.mov', p / 'place.json')
    film = render(p / 'pass.json', False)
    decoded = np.frombuffer(subprocess.check_output(['ffmpeg', '-v', 'error', '-i', film, '-frames:v', '10', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-']), np.uint8).reshape(10, 180, 320, 3)
    errors = []
    for i, path in enumerate(files):
        rgba = np.asarray(Image.open(public / f'frame{i + 1:04}.png'), float)
        alpha = rgba[:, :, 3:] / 255
        expected = rgba[:, :, :3] * alpha + (255 if i >= 5 else 0) * (1 - alpha)
        chrome = np.asarray(Image.open(path).convert('RGB'), float)
        assert abs(chrome - expected).max() < 2.1
        diff = abs(decoded[i] - chrome)
        errors.append([diff[alpha[:, :, 0] == 1].mean(), diff[(alpha[:, :, 0] > 0) & (alpha[:, :, 0] < 1)].mean()])
    worst = np.max(errors, axis=0)
    print('Worst frame mean absolute channel errors on opaque and partial alpha', worst)
    assert worst[0] < 7 and worst[1] < 16
    print('PASS 10 frames in order, both grounds, Remotion PNG and Graphy encoded layer')
