"""Exercise a clean room with no model packs or private index."""
import json
from pathlib import Path
import shutil
import subprocess
import tempfile

def call(*args, fails=False):
    result = subprocess.run(['./studio',*args], cwd=root, capture_output=True, text=True)
    assert (result.returncode != 0) == fails, (args,result.stdout,result.stderr)
    return result.stdout

with tempfile.TemporaryDirectory(prefix='graphy test ') as folder:
    root = Path(folder)
    for path in ('.venv','engine','examples','templates','motion','skills','research'):
        (root/path).symlink_to(Path(path).resolve())
    shutil.copy('studio',root)
    (root/'library').mkdir()
    for item in ('routes.tsv','profiles.tsv','genre-leads.tsv','studies.template'):
        shutil.copy(Path('library')/item, root/'library')
    call('init','empty')
    assert json.loads(call('preflight','empty/edit.json',fails=True))['issues']
    call('start','cut','first edit')
    assert not json.loads(call('preflight','first edit/edit.json'))['issues']
    call('start','cut','first edit',fails=True)
    call('preview','first edit/edit.json','1','1')
    for name in ('cards','press','stage','meridian','drift','helix'):
        call('start',name,name)
        if (root/name/'design.py').exists():
            call('draw',name,'--still','3')
            assert (root/name/'art.png').stat().st_size > 10000
            call('draw',name,'--still','3',fails=True)
    call('study-dir',fails=True)
    call('study-dir','examples/cut','../bad',fails=True)
    call('study-dir','examples/cut')
    assert json.loads(call('refcheck'))['verified'] == ['S01']
    call('note','S01','0','1','opening','First shot','Inspect first frame')
    assert json.loads(call('cards','opening'))[0]['id']=='S01'
    assert json.loads(call('explore','opening'))['results']
    call('desk')
    assert (root/'projects/references/index.html').exists()
    call('new','raw','examples/rhythm.mp4')
    assert json.loads((root/'raw/edit.json').read_text())['version']==2
    call('unknown',fails=True)
    print('PASS starters, non-overwrite, preflight, draft, study and note retrieval')
