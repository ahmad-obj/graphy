"""Search the local studies. All paths and sampled media stay in projects."""
from pathlib import Path
import os, math, json, re
from PIL import Image, ImageOps, ImageDraw
import numpy as np

root = Path('projects/references')

def metrics(key):
    if not re.fullmatch(r'[IYSV][0-9]{2}', key):
        raise ValueError('Use a valid reference ID (e.g. S01, Y01, I01)')
    return json.loads((root / key / 'stats.json').read_text())

def strip(key, start, length=2.4, count=8):
    d = metrics(key)
    start = float(start)
    length = float(length)
    count = int(count)
    if start < 0 or start >= d['duration'] or length <= 0 or not 2 <= count <= 30:
        raise ValueError('Invalid sample range')
    path = root / key
    first = max(0, math.ceil(start * 5 - .5 - 1e-8))
    last = min(d['frames'] - 1, math.ceil(min(start + length, d['duration']) * 5 - .5 - 1e-8) - 1)
    if last < first:
        raise ValueError('No 5 fps sample in this interval. Inspect the original.')
    frames = [int(round(v)) for v in np.linspace(first, last, min(count, last - first + 1))]
    count = len(frames)
    video = next(x for x in d['streams'] if x['codec_type'] == 'video')
    w = min(192, round(108 * video['width'] / video['height']))
    board = Image.new('RGB', (count * w, 148), '#171717')
    draw = ImageDraw.Draw(board)
    for i, j in enumerate(frames):
        with Image.open(path / f'{j:05}.jpg') as pic:
            board.paste(ImageOps.fit(pic, (w, 108)), (i * w, 0))
        draw.text((i * w + 1, 108), f'{j / 5 + .1:.1f}s')
    if (path / 'rms.npy').exists():
        raw = np.load(path / 'rms.npy')
        cut = raw[frames[0] * 10:(frames[-1] + 1) * 10]
        for j, x in enumerate(cut):
            left = round(j * board.width / len(cut))
            draw.line((left, 145, left, 145 - 20 * float(x) / max(raw.max(), .00001)), fill='#a4e47a', width=2)
    out = path / f'pass-{start:g}-{length:g}-{count}.jpg'
    board.save(out, quality=94)
    return out

def cards():
    p = Path('library/studies.tsv')
    if not p.is_file():
        return
    for line in p.read_text().splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        k, span, tags, seen, use = line.split('\t')
        yield k, span, tags, seen, use

def lookup(*terms):
    q = re.findall(r'\w+', ' '.join(terms).lower())
    ranked = []
    for row in cards():
        words = re.findall(r'\w+', ' '.join(row).lower())
        score = sum(1 for w in q if w in words) + sum(2 for w in q if w in row[2].lower().split())
        if score or not q:
            ranked.append((score, row))
    for _, row in sorted(ranked, key=lambda r: -r[0])[:4]:
        k, span, tags, seen, use = row
        print(k, span, tags, '\n', seen, '\n', use)
        if (root / k / 'stats.json').exists():
            a, b = map(float, span.split('-'))
            print(strip(k, a, b - a))

def build(stills_dir=None):
    rows = []
    from refmedia import available
    for key, span, tags, seen, use in cards():
        if not available(key):
            continue
        d = metrics(key)
        src = Path(d['source'][0])
        a, b = map(float, span.split('-'))
        rows.append(dict(key=key, span=span, a=a, b=b, title=src.stem, url=src.as_uri(), tags=tags, seen=seen, use=use, strip=str(strip(key, a, b - a).relative_to(root))))
    assets_env = stills_dir or os.environ.get('GRAPHY_STILLS_DIR')
    if assets_env and Path(assets_env).is_dir():
        for i, src in enumerate(sorted(p for p in Path(assets_env).iterdir() if p.suffix.lower() in ('.jpg', '.jpeg', '.png', '.webp'))):
            thumbnail = root / f'still-{i + 1}.jpg'
            with Image.open(src) as im:
                thumb = im.convert('RGB')
                thumb.thumbnail((450, 250))
                thumb.save(thumbnail, quality=92)
            rows.append(dict(key=f'F{i + 1:02}', span='', a=0, b=0, title=src.stem, url=src.resolve().as_uri(), tags='still reference', seen='User-supplied reference still.', use='Study composition and light only. Do not use as production media.', strip=thumbnail.name, still=True))
    root.mkdir(parents=True, exist_ok=True)
    (root / 'index.html').write_text(Path('library/studies.template').read_text().replace('DATA_HERE', json.dumps(rows).replace('<', '\\u003c')))

def timing(key, start, end):
    """Frame samples near major picture changes, not a cut detector."""
    import subprocess as sp
    from editor import cache, stamp
    d = metrics(key)
    a, b = float(start), float(end)
    from refmedia import available
    if not available(key):
        raise ValueError('Original unavailable or changed. Run ./studio refcheck FOLDER')
    src = d['source'][0]
    if not 0 <= a < b <= d['duration'] + .01 or b - a > 20:
        raise ValueError('Choose a 0–20 second interval inside the clip')
    out = cache(['timing', stamp(__file__), stamp(src), a, b], '.json')
    if out.exists():
        return json.loads(out.read_text())
    raw = sp.check_output(['ffmpeg', '-v', 'error', '-threads', '3', '-ss', str(a), '-i', src, '-t', str(b - a), '-vf', 'fps=30,scale=144:80', '-pix_fmt', 'gray', '-f', 'rawvideo', '-'])
    diff = np.abs(np.diff(np.frombuffer(raw, np.uint8).reshape(-1, 144 * 80).astype(np.int16), axis=0)).mean(1)
    times = []
    for j in np.argsort(-diff):
        pos = round(a + (int(j) + 1) / 30, 3)
        if all(abs(pos - t) > .3 for t in times):
            times.append(pos)
        if len(times) >= 3:
            break
    sound = root / key / 'rms.npy'
    peaks = []
    if sound.exists():
        energy = np.diff(np.load(sound))
        part = energy[round(a * 50):round(b * 50)]
        for j in np.argsort(-part):
            t = round((round(a * 50) + j + 1) / 50, 3)
            if part[j] <= 0:
                break
            if all(abs(t - x) > .24 for x in peaks):
                peaks.append(float(t))
            if len(peaks) >= 3:
                break
    result = dict(key=key, window=[a, b], visual_changes_s=times, audio_rises_s=peaks)
    out.write_text(json.dumps(result))
    return result

if __name__ == '__main__':
    build()

def note(key, start, end, tags, observation, principle):
    """Append one measured study window without touching existing annotations."""
    from refmedia import available
    data = metrics(key)
    if not available(key):
        raise ValueError('Source changed. Run ./studio refcheck FOLDER')
    start, end = float(start), float(end)
    if not 0 <= start < end <= data['duration']:
        raise ValueError('Range outside reference')
    for value in (tags, observation, principle):
        if not value.strip() or any(c in value for c in '\t\n\r'):
            raise ValueError('Use nonempty single-line text without tabs')
    span = f"{abs(start)}-{end}"
    if 'e' in span or any(k == key and float(s.split('-')[0]) == start for k,s,*_ in cards()):
        raise ValueError('Use a unique start in ordinary decimal seconds')
    sheet = strip(key, start, end-start)
    path = Path('library/studies.tsv')
    newline = path.exists() and path.stat().st_size and not path.read_bytes().endswith(b'\n')
    with path.open('a') as f:
        if newline:
            f.write('\n')
        print(key, span, tags, observation, principle, sep='\t', file=f)
    return sheet
