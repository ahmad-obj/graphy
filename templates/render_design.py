"""Local frame renderer shared by Graphy's print and motion designs."""
import argparse
from functools import lru_cache
import json
import os
from pathlib import Path
import subprocess
import tempfile
from PIL import ImageFont

ROOT = Path(__file__).resolve().parent
settings = json.loads((ROOT / 'settings.json').read_text())

def ease(t):
    x = max(0, min(1, t))
    return x*x*(3-2*x)

@lru_cache(None)
def font(face, size):
    name = 'DejaVu' + face + '.ttf'
    directory = os.getenv('GRAPHY_FONTS', '')
    try:
        return ImageFont.truetype(str(Path(directory) / name), size)
    except OSError:
        raise SystemExit(f'Install DejaVu fonts or set GRAPHY_FONTS to a directory containing {name}')

def label(draw, xy, text, size, fill, face='Sans', anchor='mm', limit=None):
    f = font(face, size)
    if limit and f.getlength(text) > limit:
        f = font(face, max(1, int(size*limit/f.getlength(text))))
    draw.text(xy, text, fill, font=f, anchor=anchor)

def render(frame):
    p = argparse.ArgumentParser()
    p.add_argument('--still', type=float, metavar='SECONDS')
    p.add_argument('--name', default='art', help='output basename')
    args = p.parse_args()
    if not args.name or Path(args.name).name != args.name:
        p.error('Use a filename without directories')
    seconds, fps = settings['seconds'], settings['fps']
    if not (1 <= seconds <= 120 and isinstance(fps, int) and 1 <= fps <= 60):
        p.error('Use 1–120 seconds and integer fps from 1 to 60')
    still = args.still is not None
    if still and not 0 <= args.still <= seconds:
        p.error('Still time outside design')
    suffix = '.png' if still else '.mp4'
    out = ROOT / (args.name + suffix)
    if out.exists():
        p.error('Output exists. Use --name v2 or another fresh name')
    with tempfile.TemporaryDirectory(dir=ROOT) as tmp:
        target = Path(tmp) / out.name
        if still:
            frame(args.still/seconds).save(target)
        else:
            first = frame(0)
            count = round(seconds*fps)
            cmd = ['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','rgb24','-s',
                   '%dx%d' % first.size,'-r',str(fps),'-i','-','-an','-c:v','libx264',
                   '-crf','16','-pix_fmt','yuv420p','-movflags','+faststart',str(target)]
            with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
                for i in range(count):
                    im = frame(i/(count-1)) if i else first
                    if im.size != first.size or im.mode != 'RGB':
                        raise ValueError('Expected a fixed canvas in RGB')
                    proc.stdin.write(im.tobytes())
            if proc.returncode:
                raise SystemExit('Encoding failed')
        os.link(target, out)
    print(out)
