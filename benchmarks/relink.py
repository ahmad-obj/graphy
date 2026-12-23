from changes import *
from editor import save
from tempfile import TemporaryDirectory
from timeline import read
with TemporaryDirectory() as tmp:
    p=Path(tmp);a=p/'a';b=p/'b';a.mkdir();b.mkdir()
    base=p/'edit.json';finger=p/'ids.json'
    for i,name in enumerate(['video','music','captions']):(a/name).write_bytes(bytes([i])*20)
    save(base,dict(shots=[dict(src='a/video',seconds=1)],audio=[dict(src='a/music')],subs='a/captions'))
    manifest(base,finger)
    for i,name in enumerate(['video','music','captions']):
        (a/name).rename(b/str(i));(a/name).write_bytes(bytes([222])*20)
    relink(base,p/'linked.json',finger,b)
    data=read(p/'linked.json')[1]
    assert data['version']==2 and data['shots'][0]['src']=='b/0' and data['audio'][0]['src']=='b/1' and data['subs']=='b/2'
    assert data['shots'][0]['id']==read(base)[1]['shots'][0]['id']
    (b/'1').write_bytes(b'corrupted')
    try:relink(base,p/'wrong.json',finger,b)
    except ValueError:pass
    else:raise AssertionError('wrong media accepted')
    assert not (p/'wrong.json').exists()
    print('PASS legacy migration, stable ID, renamed files, same-size decoy and no partial output on mismatch')
