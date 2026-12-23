"""Read English labels, estimate global image movement and combine evidence for selects."""
import ctypes as c, ctypes.util, json, re, hashlib, os
from pathlib import Path
import numpy as np
import cv2
from editor import stamp, cache, video_duration, save
from guide import terms
MODEL = Path('models/ocr/eng.traineddata')

def _load_tesseract():
    candidates = [cand for cand in (
        c.util.find_library('tesseract'),
        'libtesseract.so.5',
        'libtesseract.so',
        'libtesseract.dylib',
        '/opt/homebrew/lib/libtesseract.dylib',
        '/usr/local/lib/libtesseract.dylib',
    ) if cand]
    for lib in candidates:
        try:
            return c.CDLL(lib)
        except OSError:
            continue
    raise ValueError('OCR unavailable. Use ./studio visual or install system libtesseract5 / tesseract.')

class OCR:
    def __init__(self):
        if not MODEL.exists() or hashlib.sha256(MODEL.read_bytes()).hexdigest() != Path('research/ocr.sha256').read_text().split()[0]:
            raise ValueError('English OCR model absent or changed. Run ./setup --with-ai.')
        self.api = _load_tesseract()
        a = self.api
        a.TessBaseAPICreate.restype = a.TessBaseAPIGetTsvText.restype = c.c_void_p
        self.handle = c.c_void_p(a.TessBaseAPICreate())
        if not self.handle or a.TessBaseAPIInit3(self.handle, os.fsencode(MODEL.parent), b'eng'):
            self.close()
            raise ValueError('Tesseract initialization failed')
        a.TessBaseAPISetPageSegMode(self.handle, 11)
        a.TessBaseAPISetVariable(self.handle, b'user_defined_dpi', b'150')

    def close(self):
        if self.handle:
            self.api.TessBaseAPIDelete(self.handle)
            self.handle = None

    def words(self, im):
        a = self.api
        h, w = im.shape
        im = np.ascontiguousarray(im, dtype=np.uint8)
        a.TessBaseAPISetImage(self.handle, c.c_void_p(im.ctypes.data), w, h, 1, im.strides[0])
        t = c.c_void_p(a.TessBaseAPIGetTsvText(self.handle, 0))
        if not t:
            return []
        try:
            rows = c.string_at(t).decode(errors='replace').splitlines()
        finally:
            a.TessDeleteText(t)
        out = []
        for row in rows:
            v = row.split('\t', 11)
            if len(v) != 12 or v[0] != '5' or float(v[10]) < 42 or not re.search(r'\w', v[11]):
                continue
            x, y, b, d = map(int, v[6:10])
            out.append(dict(text=v[11], box=[round(n, 4) for n in (x / w, y / h, b / w, d / h)], confidence=round(float(v[10])), verify_number=bool(re.search(r'\d', v[11]))))
        return out

def flow(a, b):
    # Image-plane direction only. A pan can move the image opposite to the camera.
    if a is None or b is None:
        return 'unknown'
    points = cv2.goodFeaturesToTrack(a, 160, .015, 7)
    if points is None or len(points) < 10:
        return 'unknown'
    q, ok, err = cv2.calcOpticalFlowPyrLK(a, b, points, None)
    good = (ok.ravel() == 1) & (err.ravel() < 18)
    if good.sum() < max(8, len(points) * .45):
        return 'cut or uncertain'
    vec = (q - points).reshape(-1, 2)[good]
    dx, dy = np.median(vec, axis=0)
    if np.mean(np.linalg.norm(vec - [dx, dy], axis=1) < 3) < .6:
        return 'mixed'
    if max(abs(dx), abs(dy)) < 1.5:
        return 'stable'
    return ('right' if dx > 0 else 'left') if abs(dx) > abs(dy) else ('down' if dy > 0 else 'up')

def scan(file, step=2, at=0, length=60):
    step, at, length = map(float, (step, at, length))
    if not (.1 <= step <= 120 and 0 <= at < video_duration(file) and 0 < length <= 3600):
        raise ValueError('Check step, start and duration')
    if not MODEL.exists():
        raise ValueError('English OCR model not installed. Run ./setup --with-ai or use ./studio visual.')
    key = [stamp(file), stamp(__file__), stamp(MODEL), step, at, length]
    path = cache(key, '.scan.json')
    if path.exists():
        return path
    reader = OCR()
    cap = cv2.VideoCapture(str(file))
    rows = []
    end = min(video_duration(file), at + length)

    def frame(t, bound):
        cap.set(cv2.CAP_PROP_POS_MSEC, float(t) * 1000)
        ok, pic = cap.read()
        if not ok:
            return None
        a = cv2.cvtColor(pic, cv2.COLOR_BGR2GRAY)
        scale = min(1, bound / max(a.shape))
        return cv2.resize(a, None, fx=scale, fy=scale, interpolation=cv2.INTER_AREA)

    try:
        for t in np.arange(at, end, step):
            gray = frame(t, 1440)
            if gray is None:
                continue
            small = cv2.resize(gray, None, fx=480 / max(gray.shape), fy=480 / max(gray.shape), interpolation=cv2.INTER_AREA)
            after = frame(t + .12, 480) if t + .12 < end else None
            if after is not None and after.shape != small.shape:
                after = cv2.resize(after, small.shape[::-1])
            rows.append(dict(at=round(float(t), 3), motion=flow(small, after), words=reader.words(gray)))
    finally:
        reader.close()
        cap.release()
    if not rows:
        raise ValueError('No samples decoded')
    tmp = path.with_suffix(f'.{os.getpid()}.part')
    save(tmp, dict(source=str(file), step=step, samples=rows))
    tmp.replace(path)
    return path

def select(query, file, at=0, length=60, step=2, words=None):
    path = scan(file, step, at, length)
    rows = json.loads(path.read_text())['samples']
    at, length, step = map(float, (at, length, step))
    transcript = json.loads(Path(words).read_text()) if words else []
    q = terms(query)
    hits = []
    end = min(video_duration(file), at + length)
    for row in rows:
        t = row['at']
        labels = [w for w in row['words'] if terms(w['text']) & q]
        spoken = set().union(*(terms(w[2]) & q for w in transcript if t <= w[0] < min(end, t + step)))
        matches = spoken | set().union(*(terms(w['text']) & q for w in labels))
        if row['motion'] in q:
            matches.add(row['motion'])
        if not matches:
            continue
        hits.append(dict(at=t, handles=[max(0, t - .5), min(end, t + step + .5)], matches=sorted(matches), motion=row['motion'], labels=labels[:5], spoken=sorted(spoken)))
    hits.sort(key=lambda x: (-len(x['matches']), -len(x['labels'])))
    return dict(source=str(file), index=str(path), hits=hits[:3], status='inspect candidate frames' if hits else 'no label, transcript or motion match', fallback='Use studio visual for picture semantics. Confirm all numbers.')
