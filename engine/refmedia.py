"""Verify study source identity. Keep all local paths and digests in the private project."""
from pathlib import Path
import hashlib,json,os,sys,tempfile
from editor import stamp

ROOT=Path('projects/references')
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def available(key):
    try:
        expected=json.loads((ROOT/key/'stats.json').read_text())['source']
        return stamp(expected[0])==expected
    except (OSError,KeyError,ValueError,IndexError):return False

def audit(search=None):
    sources=sorted(ROOT.glob('[IYSV][0-9][0-9]/stats.json'))
    if not sources:raise ValueError('No local study media installed')
    candidates={}
    if search:
        folder=Path(search)
        if not folder.is_dir():raise ValueError('Supply a local folder')
        for p in folder.rglob('*'):
            if not p.is_symlink() and p.is_file() and p.suffix.lower() in {'.mp4','.webm','.mkv','.mov'}:
                candidates.setdefault(p.stat().st_size,[]).append(p)
    seen={};report={'verified':[],'relinked':[],'missing_or_changed':[],'duplicates':[]}
    for f in sources:
        d=json.loads(f.read_text())
        key=f.parent.name;path=Path(d['source'][0])
        known=d.get('sha256')
        if available(key) and (not known or known==digest(path)):
            report['verified'].append(key)
            if not known:d['sha256']=digest(path)
        elif known:
            matches=[p for p in candidates.get(d['source'][1],[]) if digest(p)==known]
            if len(matches)!=1:
                report['missing_or_changed'].append(key);continue
            d['source']=stamp(matches[0]);report['relinked'].append(key)
        else:
            report['missing_or_changed'].append(key);continue
        check=d['sha256']
        if check in seen:report['duplicates'].append([seen[check],key])
        seen[check]=key
        if not known or key in report['relinked']:
            with tempfile.NamedTemporaryFile(mode='w',dir=f.parent,delete=False) as tmp:json.dump(d,tmp,indent=2)
            os.replace(tmp.name,f)
    report['distinct_bytes']=len(seen)
    return report
if __name__=='__main__':
    result=audit(*sys.argv[1:])
    print(json.dumps(result))
    if result['relinked']:print('Rebuild local playback links with ./studio desk')
    if result['missing_or_changed']:sys.exit(1)
