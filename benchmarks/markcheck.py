"""Manual observations survive renames and never transfer to a different source."""
from tempfile import TemporaryDirectory
from pathlib import Path
import marks, scout
from editor import ff

with TemporaryDirectory() as d:
    marks.ROOT = Path(d) / 'private'
    file = Path(d) / 'clip.mp4'
    ff('-f', 'lavfi', '-i', 'testsrc2=size=320x180:r=30:d=2', '-c:v', 'libx264', file)
    saved = marks.mark(file, .1, .5, 'test observation')
    assert saved.with_suffix('.jpg').is_file()
    renamed = file.rename(file.with_name('again.mp4'))
    r = scout.scout('observation', renamed, 0, 1, .5)
    assert r['hits'][0]['sample_s'] == .3 and r['status'] == 'saved marks only'
    assert not marks.matching(r['sha256'], 'observation', .6, 1, 1)
    assert not marks.matching(r['sha256'], 'observation motion=left', 0, 1, 1)
    assert not marks.matching(r['sha256'], 'observation zebra', 0, 1, 1)
    assert not marks.matching('0' * 64, 'observation', 0, 1, 1)
    for args in [(-1, .4, 'title'), (0, 80, 'title'), (0, .2, '')]:
        try:
            marks.mark(renamed, *args)
        except ValueError:
            continue
        raise AssertionError('invalid mark')
    print('PASS rename, preview, manual disclosure, time and motion bounds, wrong file and invalid inputs')
