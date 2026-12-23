"""Reversible time removal and two-pass stabilization for Graphy."""
from pathlib import Path
import json,math,os,re,tempfile,uuid,subprocess
import numpy as np
from editor import audio,duration,video_duration,stamp,ff
from timeline import derive,write
from changes import shot
from mix import expression

def retained(start,end,a,b):
    if start<min(end,a):yield start,min(end,a),start
    if max(start,b)<end:yield max(start,b),end,max(start,b)-(b-a)

def trim_lane(layer,start,stop,full,at):
    result=dict(layer,at=at,seconds=stop-start)
    result['in']=layer.get('in',0)+start
    for fade,t in [('fade_in',start),('fade_out',full-stop)]:
        if t<=1e-8:continue
        if t+1e-8<layer.get(fade,0):raise ValueError('Cut intersects a fade. Move it or print a stem first.')
        result.pop(fade,None)
    if result.get('envelope'):
        points=layer['envelope'];expression(points)
        times,values=zip(*points)
        cuts=[start]+[x for x in times if start+1e-7<x<stop-1e-7]+[stop]
        result['envelope']=[[t-start,float(np.interp(t,times,values))] for t in cuts]
    return result

def subs_after(file,a,b):
    def parse(t):
        h,m,s=re.split(':',t)
        return int(h)*3600+int(m)*60+float(s.replace(',','.'))
    def clock(t):
        s,ms=divmod(round(t*1000),1000);m,s=divmod(s,60);h,m=divmod(m,60)
        return f'{h:02}:{m:02}:{s:02},{ms:03}'
    result=[];review=[]
    for block in re.split(r'\n\s*\n',file.read_text(encoding='utf-8-sig').strip()):
        lines=block.splitlines()
        if len(lines)<3 or not lines[0].isdigit():raise ValueError('Only numbered SRT supported')
        match=re.fullmatch(r'(\d+:\d\d:\d\d[.,]\d{3})\s*-->\s*(\d+:\d\d:\d\d[.,]\d{3})',lines[1].strip())
        if not match:raise ValueError('Check SRT timings')
        start,end=map(parse,match.groups())
        if end<=start:raise ValueError('Nonpositive SRT duration')
        keep=list(retained(start,end,a,b))
        if not keep:continue
        left=keep[0][2];x,y,z=keep[-1];right=z+y-x
        if clock(left)==clock(right):continue
        if start<b and end>a:review.append(len(result)+1)
        result.append('\n'.join([str(len(result)+1),f'{clock(left)} --> {clock(right)}',*lines[2:]]))
    return '\n\n'.join(result)+'\n',review

def ripple(src,out,start,end):
    root,d=derive(src,out);fps=d.get('fps',30)
    a,b=[round(float(x)*fps) for x in (start,end)]
    total=sum(round(s['seconds']*fps) for s in d['shots'])
    if not 0<=a<b<=total or b-a==total:raise ValueError('Keep at least one frame and delete a nonempty interval')
    shots=[];cursor=0
    for s in d['shots']:
        stop=cursor+round(s['seconds']*fps)
        for x,y,z in retained(cursor,stop,a,b):
            if x==cursor and y==stop:shots.append(s);continue
            if any(k in s for k in ('layers','focus_keys','masks','time_map','fade','blur_keys','hold','reveal')):
                raise ValueError('Cut crosses animated or timed picture. Bake or split it first.')
            part=dict(s,seconds=(y-x)/fps)
            if x!=cursor:
                part['in']=s.get('in',0)+(x-cursor)/fps*s.get('speed',1)
                if cursor<a:part['id']=s['id']+'-'+uuid.uuid4().hex[:8]
            shots.append(part)
        cursor=stop
    d['shots']=shots
    a/=fps;b/=fps
    layers=[]
    for layer in d.get('audio',[]):
        at=layer.get('at',0)
        full=min(duration(root/layer['src'])-layer.get('in',0),layer.get('seconds',math.inf))
        if full<=0:raise ValueError('Invalid layer length')
        for x,y,z in retained(at,at+full,a,b):
            if z>=(total/fps-b+a)-1e-8:continue
            if x==at and y==at+full:layers.append(dict(layer,at=z))
            else:layers.append(trim_lane(layer,x-at,y-at,full,z))
    d['audio']=layers;review=[];side=None
    if d.get('subs'):
        text,review=subs_after(root/d['subs'],a,b)
        if text.strip():
            side=Path(out).with_suffix('.srt')
            with side.open('x') as f:f.write(text)
            d['subs']=side.name
        else:d.pop('subs')
    try:write(out,d)
    except Exception:
        if side:side.unlink()
        raise
    return dict(removed_s=[a,b],remaining_frames=total-round((b-a)*fps),review_cues=review,review='Replay the seam for clicks, clipped words and changed meaning')

def stabilize(src,out,num,smoothing=10):
    root,d,s=shot(src,out,num);smooth=int(smoothing)
    if not 1<=smooth<=100:raise ValueError('Use 1–100 smoothing frames')
    if s.get('speed',1)!=1 or any(k in s for k in ('time_map','masks','focus_keys','blur','blur_keys','tracked_attachment')):
        raise ValueError('Start from untracked normal speed picture')
    file=root/s['src'];fps=d.get('fps',30);frames=round(s['seconds']*fps)
    at=s.get('in',0);length=frames/fps
    if frames<10 or at<0 or at+length>video_duration(file)+.001:raise ValueError('Check source handles and shot length')
    tag=stamp(file)
    target=Path(out).with_suffix('.stabilized.mkv')
    if target.exists():raise FileExistsError(target)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        tmp=Path(tmp)
        params=['ffmpeg','-nostdin','-v','error','-threads','2','-ss',str(at),'-t',str(length),'-i',str(file.resolve()),'-an','-vf']
        common=f'fps={fps},format=yuv420p,'
        for args in [[common+'vidstabdetect=result=motion.trf:shakiness=5:accuracy=12','-f','null','-'],
                     [common+f'vidstabtransform=input=motion.trf:smoothing={smooth}:optzoom=1:crop=black','-c:v','ffv1','-threads','2','stable.mkv']]:
            subprocess.run(params+args,cwd=tmp,env=dict(os.environ,OMP_NUM_THREADS='2'),check=True)
        video=tmp/'stable.mkv'
        if stamp(file)!=tag or abs(duration(video)-length)>.6/fps:raise ValueError('Stabilized duration or source changed')
        if not s.get('mute') and audio(file):
            offset=sum(round(item['seconds']*fps) for item in d['shots'][:int(num)-1])/fps
            d.setdefault('audio',[]).append(dict(src=s['src'],at=offset,seconds=length,role='dialogue',gain=s.get('gain',1),**{'in':at}))
        s.update(src=target.name,mute=True,**{'in':0})
        os.link(video,target)
        try:write(out,d)
        except Exception:
            target.unlink()
            raise
    return dict(picture=target,smoothing_frames=smooth,review='Check edge crop, rolling shutter and intentional movement. Intermediate is SDR 8-bit 4:2:0.')
