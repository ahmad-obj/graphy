"""Reference-relative audio timing and delivery evidence."""
from pathlib import Path
import json,re,subprocess
import numpy as np
from scipy.signal import correlate,correlation_lags,find_peaks
from editor import analysis,cache,info,review,stamp,save,duration,video_duration,fit_title

def signal(path,at=0,seconds=30,rate=8000):
    raw=subprocess.check_output(['ffmpeg','-v','error','-ss',str(at),'-t',str(seconds),'-i',str(path),'-vn','-ac','1','-ar',str(rate),'-f','f32le','-'])
    a=np.frombuffer(raw,np.float32)
    return a-np.mean(a) if a.size else a

def sync(reference,candidate,expected_ms=0,at=0,seconds=30):
    """Positive delay means candidate audio arrives later. Ambiguous matches abstain."""
    x=signal(reference,at,seconds);y=signal(candidate,at,seconds)
    base={'window_s':[float(at),float(seconds)],'expected_ms':float(expected_ms)}
    if min(x.size,y.size)<1600 or min(x.std(),y.std())<.0001:
        return dict(base,status='unverified',reason='insufficient signal')
    corr=correlate(y,x,method='fft')/(np.linalg.norm(x)*np.linalg.norm(y))
    lag=correlation_lags(y.size,x.size)
    i=int(np.argmax(corr)); peak=float(corr[i])
    other=float(np.max(corr[np.abs(lag-lag[i])>400],initial=0))
    ms=float(lag[i])/8
    if peak<.22 or peak-other<.07:
        return dict(base,status='unverified',reason='weak or ambiguous shared audio',peak=round(peak,3))
    return dict(base,status='pass' if abs(ms-float(expected_ms))<=40 else 'fail',delay_ms=ms,peak=round(peak,3))

def subtitle_checks(path,end):
    issues=[];last=0
    def sec(t):
        h,m,s=re.split(':',t);return 3600*int(h)+60*int(m)+float(s.replace(',','.'))
    blocks=re.split(r'\n\s*\n',Path(path).read_text(encoding='utf-8-sig').strip())
    for i,b in enumerate(blocks,1):
        m=re.search(r'(\d+:\d+:\d+[.,]\d+)\s*-->\s*(\d+:\d+:\d+[.,]\d+)',b)
        if not m:issues.append([i,'invalid SRT cue']);continue
        a,z=map(sec,m.groups());lines=b[m.end():].strip().splitlines()
        if a<last-.01 or z<=a or z>end+.06:issues.append([i,a,'check order, overlap or end'])
        if not lines or len(lines)>2 or max(map(len,lines))>42:issues.append([i,a,'layout review'])
        if sum(map(len,lines))>max(0,z-a)*21:issues.append([i,a,'reading speed review'])
        last=z
    return issues

def preflight(edit):
    p=Path(edit);d=json.loads(p.read_text());fps=d.get('fps',30);total=0;issues=[];ids=set()
    if not isinstance(d.get('shots'),list):d['shots']=[]
    if not d.get('shots'):issues.append(['timeline','add at least one shot'])
    size=d.get('size',[])
    if not isinstance(size,list) or len(size)!=2 or any(type(n)!=int or n<=0 or n%2 for n in size):
        issues.append(['timeline','use two positive even dimensions'])
    if type(fps)!=int or not 1<=fps<=120:
        issues.append(['timeline','use integer fps from 1 to 120'])
        fps=30
    for i,s in enumerate(d.get('shots',[]),1):
        if not isinstance(s,dict) or not s.get('src') or type(s.get('seconds')) not in (int,float) or not np.isfinite(s['seconds']) or round(s['seconds']*fps)<1:
            issues.append([i,'specify src and at least one frame of finite duration'])
            continue
        f=p.parent/s['src'];length=round(s['seconds']*fps)/fps
        if s.get('in',0)<0 or not .5<=s.get('speed',1)<=2:issues.append([i,'invalid timing'])
        for mask in s.get('masks',[]):
            try:
                x,y,w,h=mask['rect'];a,b=mask['range']
                if not (0<=a<b<=length+.001 and 0<=x<x+w<=1 and 0<=y<y+h<=1):raise ValueError()
            except (ValueError,TypeError,KeyError):issues.append([i,'invalid mask'])
        if 'id' in s:
            if s['id'] in ids:issues.append([i,'duplicate shot ID'])
            ids.add(s['id'])
        if not f.is_file():issues.append([i,'missing picture'])
        elif f.suffix.lower() not in ['.png','.webp','.jpg','.jpeg'] and s.get('in',0)+length*s.get('speed',1)>video_duration(f)+.05:issues.append([i,'picture ends early'])
        if s.get('grade') and f.is_file():
            from color_ops import filters as grade_filters,metadata
            try:
                grade_filters(s['grade'])
                tags=metadata(f)
                if tags['unsupported']:issues.append([i,'grade requires external color management'])
                elif tags['status']!='tagged':issues.append([i,'review missing color metadata'])
            except (KeyError,TypeError,ValueError):issues.append([i,'invalid grade'])
        if s.get('layers') and (s.get('masks') or s.get('blur')):issues.append([i,'flatten masks before layering'])
        for layer in s.get('layers',[]):
            from composite import validate
            try:validate(layer,p.parent/layer['src'],length,fps)
            except (ValueError,KeyError,TypeError,IndexError) as exc:issues.append([i,'invalid overlay '+str(exc)])
        if s.get('title'):
            if any(issue[0]=='timeline' for issue in issues):continue
            try:fit_title(s['title'],*d['size'])
            except ValueError:issues.append([i,'title overflow'])
        if s.get('reveal',0)+s.get('hold',0)>length:issues.append([i,'reveal or reading hold truncated'])
        total+=length
    for l in d.get('audio',[]):
        if not (p.parent/l['src']).is_file():issues.append([l['src'],'missing sound'])
        if l.get('at',0)>=total:issues.append([l['src'],'starts after end'])
    if d.get('subs'):
        q=p.parent/d['subs']
        issues.extend(subtitle_checks(q,total) if q.is_file() else [['captions','missing subtitles']])
    if d.get('caption_style') and d.get('subs') and (p.parent/d['subs']).is_file():
        from captions_style import compile_track
        try:compile_track(p.parent,d)
        except ValueError as exc:issues.append(['captions',str(exc)])
    return dict(duration=round(total,3),shots=len(d['shots']),issues=issues,manual=['rights','actual font layout','creative review'])

def audit(file,reference=None,expected_ms=0):
    technical=review(file,quiet=True)
    a=technical['observations']
    has_audio=any(s['codec_type']=='audio' for s in technical['media']['streams'])
    technical.update(decode='pass',timing='fail' if 'check duration drift' in a else 'pass',
        sync=sync(reference,file,expected_ms) if reference and has_audio else dict(status='unverified'),
        listening='unverified',story='unverified',visual_layout='unverified')
    path=cache([stamp(file),stamp(reference) if reference else None,expected_ms,'audit',stamp(__file__)],'.json')
    save(path,technical)
    print(json.dumps(dict(report=str(path),sync=technical['sync'],timing=technical['timing'],sheet=technical['sheet'],observations=len(a),manual=['listening','story','layout'])))
