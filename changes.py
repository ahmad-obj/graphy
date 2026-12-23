"""Reversible picture revisions. Coordinates for overlays use the final crop."""
import math,os,json
from pathlib import Path
from timeline import derive,write
from editor import video_duration,audio

def shot(src,out,num):
    root,d=derive(src,out)
    if not 1<=int(num)<=len(d['shots']):raise ValueError('Unknown shot number')
    return root,d,d['shots'][int(num)-1]

def variant(src,out,aspect):
    _,d=derive(src,out)
    sizes={'9:16':[1080,1920],'16:9':[1920,1080],'1:1':[1080,1080],'4:5':[1080,1350]}
    if aspect not in sizes:raise ValueError('Use 9:16, 16:9, 1:1 or 4:5')
    if any(s.get('tracked_attachment') or s.get('masks') or s.get('blur') or s.get('focus_keys') for s in d['shots']):
        raise ValueError('Remap crop-dependent masks and tracking before changing aspect.')
    d['size']=sizes[aspect];write(out,d)

def swap(src,out,num,clip,start=0):
    root,d,s=shot(src,out,num);at=float(start)
    if at<0 or video_duration(clip)<at+s.get('speed',1)*s['seconds']-.001:raise ValueError('Replacement must cover the shot')
    if any(s.get(key) for key in ('masks','blur','focus_keys','tracked_attachment')):raise ValueError('Rebuild source-dependent masks or tracks')
    if not s.get('mute') and audio(root/s['src']):
        if s.get('speed',1)!=1:raise ValueError('Separate retimed audio first')
        fps=d.get('fps',30)
        offset=sum(round(x['seconds']*fps) for x in d['shots'][:int(num)-1])/fps
        d.setdefault('audio',[]).append({'src':s['src'],'at':offset,'in':s.get('in',0),'role':'dialogue','seconds':round(s['seconds']*fps)/fps,'gain':s.get('gain',1)})
    s.update({'src':os.path.relpath(clip,root),'in':at,'mute':True});write(out,d)

def validate_curve(points,end):
    if len(points)<2 or points[0]!=[0,0] or any(len(p)!=2 or not all(math.isfinite(n) for n in p) for p in points):raise ValueError('Use [source,output] key pairs from [0,0]')
    if any(abs(t-end)>1e-5 for t in points[-1]):raise ValueError('Both axes must end at the shot duration to preserve joins')
    for (a,b),(x,y) in zip(points,points[1:]):
        if y<=b or not .5<=(x-a)/(y-b)<=2:raise ValueError('Each retime segment must run between 0.5x and 2x')

def retime(src,out,num,curve):
    root,d,s=shot(src,out,num);points=json.loads(Path(curve).read_text())
    validate_curve(points,s['seconds'])
    if s.get('speed',1)!=1 or (not s.get('mute') and audio(root/s['src'])) or any(s.get(k) for k in ('masks','blur','focus_keys','tracked_attachment')):
        raise ValueError('Use an untracked silent or muted shot at 1x with audio on an independent lane')
    s['time_map']=points;write(out,d)

def cover(src,out,num,keys):
    _,d,s=shot(src,out,num);fps=d.get('fps',30)
    rows=json.loads(Path(keys).read_text())
    if not 2<=len(rows)<=150 or any(len(p)!=5 or not all(math.isfinite(n) for n in p) for p in rows):
        raise ValueError('Expected [time,x,y,w,h] samples')
    if abs(rows[0][0])>.00001 or abs(rows[-1][0]-s['seconds'])>.00001:raise ValueError('Cover must span the complete shot')
    for t,x,y,w,h in rows:
        if not (0<=x<x+w<=1 and 0<=y<y+h<=1):raise ValueError('Invalid normalized rectangle')
    for a,b in zip(rows,rows[1:]):
        if round(b[0]*fps)<=round(a[0]*fps):raise ValueError('Key times must increase by at least one frame')
        left,top=min(a[1],b[1]),min(a[2],b[2])
        right,bottom=max(a[1]+a[3],b[1]+b[3]),max(a[2]+a[4],b[2]+b[4])
        s.setdefault('masks',[]).append(dict(rect=[left,top,right-left,bottom-top],range=[round(a[0]*fps)/fps,round(b[0]*fps)/fps]))
    write(out,d)

def _media(d):
    for item in d['shots']+d.get('audio',[]):yield item,'src'
    for s in d['shots']:
        for l in s.get('layers',[]):yield l,'src'
    if d.get('subs'):yield d,'subs'

def _digest(path):
    from hashlib import file_digest
    with open(path,'rb') as f:return file_digest(f,'sha256').hexdigest()

def manifest(src,out):
    """Capture content identity before a move. Do not include samples or transcripts."""
    from timeline import read
    root,d=read(src)
    names=sorted({row[k] for row,k in _media(d)})
    write(out,{n:dict(bytes=(root/n).stat().st_size,sha256=_digest(root/n)) for n in names})

def relink(src,out,manifest_path,folder):
    root,d=derive(src,out)
    fingerprints=json.loads(Path(manifest_path).read_text())
    lookup={}
    for path in sorted(Path(folder).rglob('*')):
        if path.is_file() and not path.is_symlink():
            lookup.setdefault(path.stat().st_size,[]).append(path)
    matched={}
    for row,k in _media(d):
        n=row[k]
        if n not in fingerprints:raise ValueError('Untracked input '+n)
        if n not in matched:
            sig=fingerprints[n]
            candidates=[root/n]+lookup.get(sig['bytes'],[])
            match=next((p for p in candidates if p.is_file() and p.stat().st_size==sig['bytes'] and _digest(p)==sig['sha256']),None)
            if not match:raise ValueError('No byte-identical replacement for '+n)
            matched[n]=os.path.relpath(match,root)
        row[k]=matched[n]
    write(out,d)
