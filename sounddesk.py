"""Local auditions, protected dialogue pauses and time-spanning synchronization tests."""
import json, re, math, subprocess as sp, tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from scipy.signal import resample_poly
from editor import duration,ff,cache,stamp,save
from checks import sync

def sounds(query):
    indexes=[p for p in (Path('models/field/index.json'),Path('models/sfx/index.json')) if p.is_file()]
    if not indexes:raise ValueError('Install sound packs via ./setup-extras')
    def words(text):
        return set(re.findall('[a-z]+',re.sub('([a-z])([A-Z])',r'\1 \2',text).lower()))
    q=words(query)
    if not q:return []
    candidates=[]
    for item in (row for index in indexes for row in json.loads(index.read_text())):
        name=words(item['name'])
        if q<=name|words(item['pack'])|words(item['creator']):
            candidates.append((len(q&name),item))
    selected=[];seen=set()
    for _,item in sorted(candidates,key=lambda x:-x[0]):
        if item['src'] in seen:continue
        selected.append(item);seen.add(item['src'])
        if len(selected)==5:break
    return selected

def audition(query):
    matches=sounds(query)
    if not matches:return {'matches':[]}
    out=cache([stamp(__file__),[stamp(r['src']) for r in matches]],'.wav')
    t=0;clips=[]
    for m in matches:
        a,s=sf.read(m['src'],frames=m['rate']*4,always_2d=True)
        a=resample_poly(a,48000,s,axis=0)
        a=np.repeat(a,2,axis=1) if a.shape[1]==1 else a[:,:2]
        a*=min(4,.45/max(.001,np.max(abs(a))))
        n=min(len(a),960);a[-n:]*=np.linspace(1,0,n)[:,None]
        m['preview_at']=round(t/48000,3);m['sampled_seconds']=round(len(a)/48000,3)
        clips.extend([a,np.zeros((16800,2))]);t+=len(a)+16800
    if not out.exists():sf.write(out,np.vstack(clips),48000,subtype='PCM_24')
    save(out.with_suffix('.json'),matches)
    return dict(preview=str(out),cue_list=str(out.with_suffix('.json')),matches=[(i['name'],i['preview_at'],i['seconds']) for i in matches])

def pauses(file,*protected):
    windows=[list(map(float,w.split('-'))) for w in protected]
    for a,b in windows:
        if not 0<=a<b<=duration(file)+.001:raise ValueError('Use protected windows as START-END seconds')
    cmd=['ffmpeg','-nostdin','-hide_banner','-i',str(file),'-vn','-af','silencedetect=n=-42dB:d=0.6','-f','null','-']
    log=sp.run(cmd,stderr=sp.PIPE,check=True,text=True).stderr
    rows=[]
    for start,end in re.findall(r'silence_start: ([\d.]+).*?silence_end: ([\d.]+)',log,re.S):
        a,b=float(start),float(end)
        rows.append(dict(window=[a,b],action='protect' if any(a<z and b>x for x,z in windows) else 'review',candidate=[round(a+.2,3),round(b-.2,3)]))
    out=cache([stamp(file),windows,stamp(__file__)],'.pauses.json');save(out,rows)
    return dict(report=str(out),total=len(rows),first=rows[:6],auto_removed=0)

def drift(reference,file,expected_ms=0):
    end=min(duration(file),duration(reference))
    secs=min(8,end/3)
    if secs<.5:return dict(status='unverified',reason='insufficient duration')
    rows=[sync(reference,file,expected_ms,round(t,4),secs) for t in [0,(end-secs)/2,end-secs]]
    valid=[r['delay_ms'] for r in rows if 'delay_ms' in r]
    spread=round(max(valid)-min(valid),3) if len(valid)>=2 else None
    status='fail' if any(r['status']=='fail' for r in rows) or (spread or 0)>40 else 'unverified' if len(valid)<3 else 'pass'
    return dict(status=status,spread_ms=spread,windows=rows,lip_sync='unverified')

def dialogue(file,out,mode='light'):
    if Path(out).suffix.lower()!='.wav':raise ValueError('Use a new .wav file for a derived stem')
    filters={'light':'highpass=f=65,acompressor=threshold=0.16:ratio=1.8:attack=18:release=160:makeup=1.2',
             'noise':'highpass=f=65,afftdn=nr=6:nf=-45:tn=1',
             'clicks':'adeclick=t=3'}
    if mode not in filters:raise ValueError('Use light, noise or clicks. Listen to the original too.')
    chain=filters[mode]+',alimiter=limit=0.86:level=false:latency=true'
    # Preserve discontinuities and end precisely on the source timeline, even if the video outlasts the track.
    frames=round(duration(file)*48000)
    chain='aresample=48000:async=1:first_pts=0,'+chain+f',apad=whole_len={frames},atrim=end_sample={frames}'
    ff('-i',file,'-map','0:a:0','-af',chain,'-c:a','pcm_s24le',out)
    return dict(source=file,stem=out,filter=chain,delta_s=round(duration(out)-duration(file),5),review='Compare room tone, breaths and word endings at matched level')
