"""Conservative single-speaker crop proposals. No biometric identification."""
from pathlib import Path
import numpy as np
import cv2
from timeline import derive,write
from editor import stamp,cache,save,video_duration
import json

def samples(path,start,seconds,step):
    cascade=Path('models/face/yunet.onnx')
    model=cv2.FaceDetectorYN_create(str(cascade),'',(640,360),.84,.3,100)

    key=cache([stamp(path),stamp(cascade),stamp(__file__),start,seconds,step],'.boxes.json')
    if key.exists():return json.loads(key.read_text()),key
    cap=cv2.VideoCapture(str(path));rows=[]
    try:
        for t in np.arange(0,seconds,step):
            cap.set(cv2.CAP_PROP_POS_MSEC,(start+t)*1000)
            ok,img=cap.read()
            boxes=[]
            if ok:
                h,w=img.shape[:2];small=cv2.resize(img,(640,round(640*h/w)),interpolation=cv2.INTER_AREA)
                model.setInputSize((640,small.shape[0]))
                _,faces=model.detect(small)
                for x,y,b,d in ([] if faces is None else faces[:,:4]):
                    boxes.append([round(float(x)/640,4),round(float(y)/small.shape[0],4),round(float(b)/640,4),round(float(d)/small.shape[0],4)])
            rows.append([round(float(t),4),boxes])
    finally:cap.release()
    if not rows or not any(boxes for _,boxes in rows):raise ValueError('No reliable candidate. Use manual focus keys.')
    data=dict(aspect=w/h,rows=rows);save(key,data)
    return data,key

def path_keys(data,ratio):
    window=ratio/data['aspect']
    if window>=1:raise ValueError('Need source wider than requested crop')
    keys=[];review=[];last=None
    for t,boxes in data['rows']:
        if len(boxes)!=1:
            review.append([t,'multiple or missing subjects']);continue
        x,y,w,h=boxes[0]
        target=min(1,max(0,(x+.5*w-.5*window)/(1-window)))
        if last is not None and abs(target-last)>.22:
            review.append([t,'jump or possible cut']);continue
        focus=target if last is None else last if abs(target-last)<.03 else last+.55*(target-last)
        left=focus*(1-window)
        if x<left or x+w>left+window:review.append([t,'face crosses crop'])
        keys.append([t,round(focus,5)]);last=focus
    if not keys:raise ValueError('No unambiguous interval. Split the shot or use manual keys.')
    # A locked shot is preferable when the whole observed subject envelope fits safely.
    if not review:
        bounds=[r[1][0] for r in data['rows']]
        low=max(0,max(x+w for x,_,w,_ in bounds)-.9*window)
        high=min(1-window,min(x for x,_,_,_ in bounds)-.1*window)
        if low<=high:
            ideal=float(np.median([x+w/2 for x,_,w,_ in bounds]))-window/2
            return [[0,round(max(low,min(high,ideal))/(1-window),5)]],[]
    # Keep only changes and their preceding hold, preserving the original timing.
    keys=[k for i,k in enumerate(keys) if not 0<i<len(keys)-1 or not keys[i-1][1]==k[1]==keys[i+1][1]]
    if len(keys)>70:raise ValueError('Split at natural cuts before tracking a long take')
    return keys,review

def portrait(src,out,step=1):
    root,d=derive(src,out);step=float(step)
    if not .25<=step<=5:raise ValueError('Use 0.25 to 5 seconds between samples')
    if len(d['shots'])!=1:raise ValueError('Use a single continuous shot for this operation')
    s=d['shots'][0]
    if any(k in s for k in ['time_map','focus_keys','masks','blur','tracked_attachment']) or s.get('speed',1)!=1:raise ValueError('Use a normal speed, untracked shot')
    if s['seconds']>180:raise ValueError('Split long takes before analysis')
    data,index=samples(root/s['src'],s.get('in',0),s['seconds'],step)
    keys,issues=path_keys(data,9/16)
    d['size']=[1080,1920];s['focus_keys']=keys
    d['crop_review']={'method':'single face proposal','check':issues,'status':'review every move and gap'}
    write(out,d)
    print(json.dumps(dict(samples=len(data['rows']),keys=len(keys),uncertain=len(issues),review=issues[:4],index=str(index))))
