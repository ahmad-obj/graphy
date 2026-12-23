"""Offline studio regression checks. Run from the project root."""
from editor import *
from checks import sync, preflight
from timeline import insert, multicam, interchange, reframe
import sys

def run_suite(core_only=False):
    with tempfile.TemporaryDirectory() as tmp:
        p = P(tmp)
        f = P('examples/cut/master-1-end-v2.mp4').resolve()
        late = p / 'late.mp4'
        ff('-i', f, '-af', 'adelay=400:all=1,atrim=duration=6.5', '-c:v', 'copy', late)
        for path, expected, status in [(f, 0, 'pass'), (late, 0, 'fail'), (late, 400, 'pass')]:
            r = sync(f, path, expected)
            print('sync', r, flush=True)
            assert r['status'] == status
        ed = p / 'base.json'
        d = dict(version=2, size=[320, 180], fps=30, shots=[dict(id='main', src=str(f), seconds=5)])
        save(ed, d)
        switch = p / 'angles.json'
        multicam(ed, switch, late, 1, 2)
        assert len(json.loads(switch.read_text())['shots']) == 3
        interchange(switch, p / 'switch.otio')
        movie = render(switch, False)
        assert sync(f, movie)['status'] == 'pass' and abs(duration(movie) - 5) < .05
        print('Camera switch, continuous dialogue, round trip passed')
        d['shots'][0].update(focus_keys=[[0, 0], [2, 1], [4, .5]], masks=[dict(rect=[.1, .1, .25, .25], range=[.25, 2])])
        d['size'] = [180, 320]
        d['audio'] = [dict(src=str(P('examples/bed.wav').resolve()), seconds=4, fade_in=.2, fade_out=.4, envelope=[[0, .05], [2, .18], [3, .05]])]
        save(ed, d)
        m = render(ed, False)
        assert abs(duration(m) - 5) < .04
        print('Pan, time-limited matte, volume automation and fades rendered')
        d['shots'][0].update(reveal=4.9, hold=.8, title='x' * 300)
        save(ed, d)
        assert len(preflight(ed)['issues']) == 2
        print('Preflight caught long title and truncated reveal')
        if not core_only and P('models/clip/vision_model_quantized.onnx').is_file():
            from vision import find
            c1 = p / 'clip1.mp4'
            c2 = p / 'clip2.mp4'
            ff('-f', 'lavfi', '-i', 'color=c=blue:s=320x240:r=10:d=2', '-c:v', 'libx264', c1)
            ff('-f', 'lavfi', '-i', 'color=c=red:s=320x240:r=10:d=2', '-c:v', 'libx264', c2)
            hits_blue = find('solid blue screen', c1, c2, step=2)
            hits_red = find('solid red screen', c1, c2, step=2)
            assert hits_blue[0]['file'] == str(c1) and hits_red[0]['file'] == str(c2)
            print('CLIP visual queries passed')
        else:
            print('CLIP visual test skipped (--core or models/clip not installed)')

if __name__ == '__main__':
    run_suite('--core' in sys.argv)
