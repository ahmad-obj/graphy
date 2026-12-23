"""Plan bounded shot reviews from two timeline snapshots. No media reads."""
from pathlib import Path
import json,shlex

def scope(before,after):
    if Path(before).resolve().parent!=Path(after).resolve().parent:
        raise ValueError('Compare timeline versions from one project folder')
    old,new=[json.loads(Path(p).read_text()) for p in (before,after)]
    a,b=old['shots'],new['shots']
    if not a or not b:raise ValueError('Both timelines need shots')
    changed=set()
    reasons=[]
    keys=(old.keys()|new.keys())-{'shots','audio','version'}
    if any(old.get(k)!=new.get(k) for k in keys) or old.get('subs') or new.get('subs'):
        reasons.append('global settings or external captions')
        changed.update(range(len(b)))
    fps=new.get('fps',30)
    if not 0<fps<=120:raise ValueError('Invalid frame rate')
    spans=[]
    start=0
    for i,shot in enumerate(b):
        end=start+round(shot['seconds']*fps)
        if end<=start:raise ValueError('Empty shot')
        spans.append((start/fps,end/fps))
        if i>=len(a) or shot!=a[i]:
            changed.add(i)
            if i>=len(a) or end-start!=round(a[i]['seconds']*fps):
                changed.update(range(i,len(b)))
                if 'timing' not in reasons:reasons.append('timing')
        start=end
    if len(a)>len(b):
        changed.add(len(b)-1)
        reasons.append('removed ending or shot')
    if a!=b:reasons.append('picture or shot audio')
    x,y=old.get('audio',[]),new.get('audio',[])
    if x!=y:
        reasons.append('sound lanes')
        for i in range(max(len(x),len(y))):
            if i<min(len(x),len(y)) and x[i]==y[i]:continue
            for lane in [r[i] for r in (x,y) if i<len(r)]:
                at=lane.get('at',0)
                end=at+lane.get('seconds',float('inf'))
                changed.update(j for j,(s,e) in enumerate(spans) if at<e and end>s)
    def groups(indices):
        ranges=[]
        for i in sorted(indices):
            if ranges and ranges[-1][1]==i:ranges[-1][1]=i+1
            else:ranges.append([i+1,i+1])
        return ranges
    review={k for j in changed for k in (j-1,j,j+1) if 0<=k<len(b)}
    ranges=groups(review)
    return dict(changed_shots=groups(changed)[:8],reasons=reasons,
        preview_with_neighbors=[f'./studio preview {shlex.quote(str(after))} {lo} {hi}' for lo,hi in ranges[:8]],
        more_ranges=max(0,len(ranges)-8),limit='Timeline comparison only. Verify replaced files, sound tails and transitions on the export.')
