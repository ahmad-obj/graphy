"""Private exact-time editorial observations. Never modify or publish the source."""
import json,hashlib,os,sys,tempfile
from pathlib import Path
from editor import ff,video_duration
from guide import terms
ROOT=Path('projects/selects')

def mark(file,start,end,label):
    from scout import identity
    start,end=float(start),float(end)
    if not 0<=start<end<=video_duration(file):raise ValueError('Interval outside video')
    if len(label)>160 or not terms(label) or '=' in label:raise ValueError('Use a short descriptive label')
    sha=identity(file)
    key=hashlib.sha256(json.dumps([start,end,label]).encode()).hexdigest()[:24]
    folder=ROOT/sha;folder.mkdir(parents=True,exist_ok=True)
    output=folder/(key+'.json')
    if output.exists():raise FileExistsError('This interval and label are already saved')
    t=round((start+end)/2,6)
    record=dict(source_hash=sha,label=label,interval_s=[start,end],sample_s=t,kind='manual observation')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        thumb=Path(temp)/'preview.jpg'
        ff('-ss',t,'-i',file,'-frames:v',1,'-vf','scale=320:320:force_original_aspect_ratio=decrease',thumb)
        if not thumb.is_file() or identity(file)!=sha:raise ValueError('Missing preview or changed source')
        os.replace(thumb,output.with_suffix('.jpg'))
        with output.open('x') as stream:json.dump(record,stream,indent=2)
    return output

def matching(sha,query,start,end,duration):
    q=terms(query)
    if not q or '=' in query:return []
    hits=[]
    for path in sorted((ROOT/sha).glob('*.json')):
        row=json.loads(path.read_text())
        if row['source_hash']!=sha or not q<=terms(row['label']):continue
        a,b=row['interval_s'];t=row['sample_s']
        if not start<=t<end:continue
        hits.append(dict(sample_s=t,interval_s=[max(a,start),min(b,end)],handles_s=[max(0,a-.5),min(duration,b+.5)],
                         reason=['manual observation'],matched=sorted(q),thumbnail=str(path.with_suffix('.jpg')),
                         risks=['Verify observation and crop. No reuse rights implied.']))
    return sorted(hits,key=lambda r:r['sample_s'])
if __name__=='__main__':
    if len(sys.argv)!=5:sys.exit('Usage: ./studio mark FILE START END "label"')
    try:print(mark(*sys.argv[1:]))
    except (ValueError,OSError) as exc:sys.exit(str(exc))
