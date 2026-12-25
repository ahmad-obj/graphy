"""Analyze user-selected reference folders locally. Save sheets, measurements and thumbnails under projects only."""
from pathlib import Path
import sys, os, json, subprocess as sp, concurrent.futures as cf
from editor import info, video_duration, audio, stamp
import numpy as np
from PIL import Image, ImageDraw

root = Path('projects/references')

def sources(folder=None, prefix='S'):
    folder = folder or os.environ.get('GRAPHY_STUDY_DIR')
    if not folder or prefix not in ('I','Y','S','V'):
        raise ValueError('Use study-dir FOLDER [S|I|Y|V]')
    target = Path(folder).expanduser()
    if not str(target) or not target.is_dir():
        raise ValueError('Supply a local folder of authorized reference videos: ./studio study-dir /path/to/clips [PREFIX]')
    for i, p in enumerate(sorted(f for f in target.rglob('*') if f.suffix.lower() in ('.webm', '.mkv', '.mp4', '.mov'))):
        yield (f'{prefix}{i + 1:02}', p)

def analyze(item):
    root.mkdir(exist_ok=True, parents=True)
    key, p = item
    out = root / key
    out.mkdir(exist_ok=True)
    stats = out / 'stats.json'
    if stats.exists():
        old = json.loads(stats.read_text())
        if old['source'] == stamp(p):
            return
        if old.get('sha256') or old['source'][0] != stamp(p)[0]:
            raise ValueError(f'{key} is pinned. Run ./studio refcheck FOLDER before reindexing.')
    d = video_duration(p)
    w, h = 192, 108
    flags = ['ffmpeg', '-v', 'error', '-threads', '2', '-i', str(p)]
    raw = sp.check_output(flags + ['-vf', f'fps=5,scale={w}:{h}:force_original_aspect_ratio=decrease,pad={w}:{h}:(ow-iw)/2:(oh-ih)/2', '-pix_fmt', 'rgb24', '-f', 'rawvideo', '-'])
    rgb = np.frombuffer(raw, np.uint8).reshape(-1, h, w, 3)
    frames = len(rgb)
    if not frames:raise ValueError(f'No 5 fps samples for {p}')
    indices = np.linspace(0, frames - 1, 12, dtype=int)
    sheet = Image.new('RGB', (w * 4, (h + 16) * 3))
    draw = ImageDraw.Draw(sheet)
    for i, j in enumerate(indices):
        x = (i % 4) * w
        y = (i // 4) * (h + 16)
        sheet.paste(Image.fromarray(rgb[j]), (x, y))
        draw.text((x + 3, y + h), f'{key}  {j / 5 + .1:.1f}s')
    sheet.save(out / 'overview.jpg', quality=88)
    for j in range(frames):
        Image.fromarray(rgb[j]).save(out / f'{j:05}.jpg', quality=85)
    delta = np.abs(np.diff(rgb.astype(np.int16), axis=0)).mean(axis=(1, 2, 3))
    peaks = []
    for j in np.argsort(-delta):
        t = (int(j) + 1) / 5
        if all(abs(t - r[0]) > .55 for r in peaks):
            peaks.append([t, round(float(delta[j]), 2)])
        if len(peaks) >= 12:
            break
    loud = []
    if audio(p):
        wave = sp.check_output(flags + ['-vn', '-ar', '16000', '-ac', '1', '-f', 'f32le', '-'])
        a = np.frombuffer(wave, np.float32)
        n = len(a) // 320
        rms = np.sqrt(np.mean(a[:n * 320].reshape(n, 320) ** 2, axis=1))
        np.save(out / 'rms.npy', rms)
        onset = np.diff(rms)
        for j in np.argsort(-onset):
            t = (int(j) + 1) / 50
            if all(abs(t - k) > .35 for k in loud):
                loud.append(t)
            if len(loud) >= 16:
                break
    row = dict(key=key, source=stamp(p), duration=d, frames=frames, visual_changes=peaks, audio_attacks=loud, streams=info(p)['streams'])
    stats.write_text(json.dumps(row, indent=2))
    print(key, round(d, 2), p.stem[:52], flush=True)

if __name__ == '__main__':
    folder = sys.argv[1] if len(sys.argv) > 1 else None
    prefix = sys.argv[2] if len(sys.argv) > 2 else 'S'
    items = list(sources(folder, prefix))
    if not 1 <= len(items) <= 99:sys.exit('Choose 1–99 video files per prefix')
    for k, p in items:
        print(k, round(video_duration(p), 2), p.stem[:65], flush=True)
    with cf.ThreadPoolExecutor(2) as pool:
        list(pool.map(analyze, items))
