"""Associate the actual exported media with the supplied edit, then consolidate findings."""
from pathlib import Path
from fractions import Fraction
import re,json,math,subprocess
import numpy as np
from editor import info,video_duration,duration,stamp,cache,save,audio,review
from checks import preflight
from sounddesk import drift

def plan_checks(path):
    path=Path(path)
    data=json.loads(path.read_text());fps=data.get('fps',30)
    shots=data.get('shots',[])
    if not shots or not 0<fps<=120:raise ValueError('Invalid shot list or frame rate')
    base=preflight(path);issues=base['issues'];cuts=[0]
    for n,s in enumerate(shots,1):
        seconds=round(s['seconds']*fps)/fps
        cuts.append(cuts[-1]+seconds)
        if seconds<=0 or s.get('in',0)<0 or not .5<=s.get('speed',1)<=2:issues.append([n,'invalid timing'])
        if 'time_map' in s:
            from changes import validate_curve
            try:validate_curve(s['time_map'],s['seconds'])
            except (ValueError,TypeError,IndexError):issues.append([n,'invalid time map'])
        if 'focus_keys' in s:
            points=s['focus_keys']
            if not points or any(not 0<=x<=1 or not 0<=t<=seconds+.001 for t,x in points) or any(b[0]<=a[0] for a,b in zip(points,points[1:])):
                issues.append([n,'invalid crop keys'])
        for mask in s.get('masks',[]):
            try:
                x,y,w,h=mask['rect'];a,b=mask['range']
                if not (0<=a<b<=seconds+.001 and 0<=x<x+w<=1 and 0<=y<y+h<=1):raise ValueError()
            except (ValueError,TypeError,KeyError):issues.append([n,'invalid mask'])
        if n>1 and s.get('src')==shots[n-2].get('src') and s.get('in',0)==shots[n-2].get('in',0):
            issues.append([n,'review repeated source start'])
    for item in data.get('audio',[]):
        if item.get('in',0)<0 or item.get('seconds',1)<=0:issues.append([item['src'],'invalid audio trim'])
    return data,cuts,issues

def levels(file):
    windows=[]
    for start in sorted(set(round(v,3) for v in [0,max(0,duration(file)/2-1),max(0,duration(file)-2)])):
        pcm=subprocess.check_output(['ffmpeg','-v','error','-ss',str(start),'-t','2','-i',str(file),'-vn','-ac','2','-ar','48000','-f','f32le','-'])
        x=np.frombuffer(pcm,np.float32).reshape(-1,2)
        if len(x)<10:continue
        energy=np.mean(x*x)
        mono=float(np.mean(np.mean(x,axis=1)**2)/energy) if energy>1e-8 else None
        windows.append(dict(start=start,dc=round(float(abs(x.mean(axis=0)).max()),6),mono_energy_ratio=mono))
    return windows

def viewer_windows(cuts):
    """Small editorial prompts, not a rating. Use real timeline cuts only."""
    end=cuts[-1]
    windows=[]
    def put(start,stop,prompt):
        windows.append(dict(range_s=[round(max(0,start),3),round(min(end,stop),3)],question=prompt,status='unverified'))
    put(0,min(3,end),'Muted, what is happening and why should the viewer stay?')
    spans=np.diff(cuts)
    if len(spans)>1:
        shortest=int(np.argmin(spans))
        put(cuts[shortest]-.5,cuts[shortest+1]+.5,'Does the shortest shot leave time to locate its subject?')
    if len(spans)>=4:
        i=min(range(len(spans)-3),key=lambda j:np.std(spans[j:j+4])/np.mean(spans[j:j+4]))
        if np.std(spans[i:i+4])/np.mean(spans[i:i+4])<.1:
            put(cuts[i],cuts[i+4],'Four similar shot lengths. Is repetition purposeful? Check accents by ear.')
    put(end-5,end,'Does the payoff resolve the opening and hold long enough to read?')
    return windows

def report(edit,file,ref=None,expected_ms=0):
    d,cuts,issues=plan_checks(edit)
    flags=[]
    def add(level,why,at=None):
        row=dict(level=level,reason=why)
        if at is not None:row['inspect_s']=[round(max(at-.65,0),3),round(min(at+.9,cuts[-1]),3)]
        flags.append(row)
    for index,*detail in issues:
        msg=detail[-1]
        at=detail[0] if len(detail)>1 else cuts[index-1] if isinstance(index,int) and 0<index<len(cuts) else None
        add('review' if 'review' in msg else 'fail',f'{index} · {msg}',at)
    raw=review(file,quiet=True)
    v=next(s for s in info(file)['streams'] if s['codec_type']=='video')
    if [v['width'],v['height']]!=d['size']:add('fail','resolution mismatch')
    if abs(float(Fraction(v['avg_frame_rate']))-d.get('fps',30))>.01:add('fail','frame rate mismatch')
    if abs(video_duration(file)-cuts[-1])>1/d.get('fps',30)+.001:add('fail','picture duration differs from edit')
    if not audio(file) and (ref or d.get('audio')):add('fail','required sound missing')
    for line in raw['observations']:
        if 'drift' in line:add('fail',line)
        if 'peak above' in line or 'absent' in line:add('review',line)
        m=re.search(r'(?:silence|freeze|black)_start:?\s*([0-9.]+)',line)
        if m:add('review',line,float(m[1]))
    sync=drift(ref,file,expected_ms) if ref and audio(file) else {'status':'unverified'}
    if sync['status']=='fail':add('fail','reference timing outside tolerance')
    if ref and sync['status']=='unverified':add('review','not enough common signal for timing')
    measure=levels(file) if audio(file) else []
    for item in measure:
        if item['dc']>.005:add('review','possible DC offset',item['start'])
        if item['mono_energy_ratio'] is not None and item['mono_energy_ratio']<.1:add('review','stereo cancels in mono',item['start'])
    status='fail' if any(r['level']=='fail' for r in flags) else 'review' if flags else 'checks passed'
    manual={k:'unverified' for k in ['rights','meaning and chronology','opening context','readability and safe crop','motion continuity','sound balance and lip sync','device playback','audience preference']}
    out=cache([stamp(edit),stamp(file),stamp(ref) if ref else None,expected_ms,stamp(__file__)],'.delivery.json')
    save(out,dict(technical=status,findings=flags,manual=manual,viewer_windows=viewer_windows(cuts),reference=sync,levels=measure,decoded=raw,cut_times=cuts))
    return dict(technical=status,report=str(out),findings=len(flags),first=flags[:3],manual='required',reference=sync['status'])
