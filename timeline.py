"""Make derived timelines without mutating the parent edit."""
import json,os,uuid,subprocess
from pathlib import Path
from editor import duration,video_duration,audio,info,save,ff
from checks import sync
def read(src):
    src=Path(src).resolve()
    d=json.loads(src.read_text())
    if d.get('version',1) not in (1,2):raise ValueError('Unsupported timeline version')
    d['version']=2
    for i,s in enumerate(d['shots']):
        if 'id' not in s:s['id']=str(uuid.uuid5(uuid.NAMESPACE_URL,str(i)+s['src']))[:12]
    return src.parent,d

def write(out,d):
    with open(out,'x') as f:json.dump(d,f,indent=2)
    print(out)
def derive(src,out):
    parent,d=read(src)
    if Path(out).resolve().parent!=parent:raise ValueError('Save timeline variants beside the original')
    if Path(out).exists():raise FileExistsError(out)
    return parent,d
def insert(src,out,clip,at,seconds,trim=0):
    root,d=derive(src,out)
    fps=d.get('fps',30);a=round(float(at)*fps);n=round(float(seconds)*fps);b=a+n
    duration_frames=sum(round(s['seconds']*fps) for s in d['shots'])
    if a<0 or n<=0 or b>duration_frames or float(trim)<0 or float(trim)+n/fps>video_duration(clip)+.01:raise ValueError('Check insert interval')
    new=[];cur=0
    for s in d['shots']:
        end=cur+round(s['seconds']*fps)
        if cur<b and end>a:
            if any(k in s for k in ('layers','focus_keys','fade','blur_keys','masks','time_map')):raise ValueError('Flatten animated shot before splitting')
            # Move original dialogue onto its own lane so it survives replacement.
            if not s.get('mute') and audio(root/s['src']):
                if s.get('speed',1)!=1:raise ValueError('Render retimed dialogue to a stem first')
                d.setdefault('audio',[]).append(dict(src=s['src'],at=cur/fps,seconds=(end-cur)/fps,gain=s.get('gain',1),role='dialogue',**{'in':s.get('in',0)}))
            if cur<a:new.append(dict(s,seconds=(a-cur)/fps,mute=True))
            if cur<=a<end:new.append(dict(id='insert-'+uuid.uuid4().hex[:10],src=os.path.relpath(clip,root),seconds=n/fps,mute=True,**{'in':float(trim)}))
            if b<end:new.append(dict(s,id=s['id']+'-tail',seconds=(end-b)/fps,mute=True,**{'in':s.get('in',0)+(b-cur)*s.get('speed',1)/fps}))
        else:new.append(s)
        cur=end
    d['shots']=new;write(out,d)
def multicam(src,out,angle,at,seconds):
    root,d=read(src)
    if len(d['shots'])!=1 or d['shots'][0].get('speed',1)!=1:raise ValueError('Start with a single normal-speed master')
    s=d['shots'][0]
    result=sync(root/s['src'],angle)
    if result['status']=='unverified':raise ValueError('Cannot align angle confidently')
    trim=float(at)+s.get('in',0)+result['delay_ms']/1000
    print('Camera offset ms',result['delay_ms'])
    insert(src,out,angle,at,seconds,trim)
def reframe(src,out,shot,track):
    root,d=derive(src,out);s=d['shots'][int(shot)-1]
    if any(item.get('tracked_attachment') for item in d['shots']):raise ValueError('Reframe before attaching')
    rows=json.loads(Path(track).read_text())
    meta=next(m for m in info(root/s['src'])['streams'] if m['codec_type']=='video')
    w,h=meta['width'],meta['height'];num,den=map(float,meta['avg_frame_rate'].split('/'))
    crop=h*9/16
    if w<=crop:raise ValueError('Landscape source required')
    keys=[];missed=0
    for frame,x,y,confidence in rows:
        t=(frame*den/num-s.get('in',0))/s.get('speed',1)
        if t<0 or t>s['seconds']:continue
        if confidence<.75:missed+=1;continue
        if keys and t-keys[-1][0]<.4:continue
        target=min(1,max(0,(x-crop*.5)/(w-crop)))
        if keys:target=keys[-1][1]+max(-.16,min(.16,target-keys[-1][1]))
        keys.append([round(t,4),round(target,4)])
    if not keys:raise ValueError('No confident tracking samples')
    s['focus_keys']=keys;d['size']=[1080,1920]
    print('Review low confidence frames:',missed,'tracking x uses left edge as anchor')
    write(out,d)
def interchange(src,out):
    import opentimelineio as ot
    if Path(out).exists():raise FileExistsError(out)
    root,d=read(src);fps=d.get('fps',30)
    t=ot.schema.Timeline(name=Path(src).stem)
    v=ot.schema.Track(kind=ot.schema.TrackKind.Video);t.tracks.append(v)
    for s in d['shots']:
        if 'time_map' in s or s.get('speed',1)!=1:raise ValueError('Render speed changes before picture export')
        ref=ot.schema.ExternalReference(target_url=(root/s['src']).resolve().as_uri())
        r=ot.opentime.TimeRange(ot.opentime.RationalTime(round(s.get('in',0)*fps),fps),ot.opentime.RationalTime(round(s['seconds']*fps),fps))
        v.append(ot.schema.Clip(name=s['id'],source_range=r,media_reference=ref))
    ot.adapters.write_to_file(t,str(out))
    restored=ot.adapters.read_from_file(str(out))
    def signature(track):
        return [(s.name,s.media_reference.target_url,s.source_range.start_time.value,s.source_range.duration.value) for s in track]
    if signature(restored.tracks[0])!=signature(v):raise ValueError('OTIO round trip mismatch')
    print('Verified picture cuts only. Audio, effects, titles, crops and grade require separate delivery.')
