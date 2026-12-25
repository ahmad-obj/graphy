"""Shot-local, fixed-scale patch tracking with explicit uncertainty and manual overrides."""
from pathlib import Path
import json,math,subprocess,tempfile
import cv2,numpy as np
from editor import stamp,info,cache,save
from timeline import read,derive,write

def background(a,b,exclude):
    if a is None:return None
    mask=np.full_like(a,255)
    if exclude:
        x,y,w,h=exclude
        mask[max(y-5,0):y+h+5,max(x-5,0):x+w+5]=0
    p=cv2.goodFeaturesToTrack(a,120,.02,9,mask=mask)
    if p is None or len(p)<12:return None
    q,ok,err=cv2.calcOpticalFlowPyrLK(a,b,p,None)
    good=(ok.ravel()==1)&(err.ravel()<20)
    if good.sum()<max(10,len(p)*.5):return None
    v=(q-p).reshape(-1,2)[good]
    shift=np.median(v,axis=0)
    agreed=np.linalg.norm(v-shift,axis=1)<1.6
    if agreed.mean()<.65:return None
    points=p.reshape(-1,2)[good][agreed]
    if (np.ptp(points,axis=0)<np.array(a.shape[::-1])*.35).any():return None
    return [round(float(x),3) for x in shift]

def locate(img,template):
    h,w=template.shape
    scores=cv2.matchTemplate(img,template,cv2.TM_CCOEFF_NORMED)
    _,best,_,(x,y)=cv2.minMaxLoc(scores)
    scores[max(0,y-h//2):y+h//2+1,max(0,x-w//2):x+w//2+1]=-1
    if best<.74:return None,'lost'
    if best-float(scores.max())<.085:return None,'ambiguous'
    return [x,y,w,h],'matched'

def analyze(frames,seeds):
    prev=last=template=None
    pending=None;rows=[]
    for i,img in enumerate(frames):
        h,w=img.shape
        move=background(prev,img,last)
        if i in seeds:
            box=seeds[i]
            x,y,b,d=box
            if not (0<=x<=w-b and 0<=y<=h-d and min(b,d)>=6):raise ValueError('Box outside frame or too small')
            template=img[y:y+d,x:x+b].copy()
            if template.std()<5:raise ValueError('Choose a patch with visible detail')
            state='manual';pending=None
        else:
            box,state=locate(img,template)
            if box and last is None:
                if pending and math.dist(pending[:2],box[:2])<=max(box[2:]):
                    state='reacquired'
                else:pending=box;box=None;state='tentative'
            elif box and math.dist(last[:2],box[:2])>max(20,max(box[2:])):
                pending=box;box=None;state='jump'
            else:pending=None
        relative=None
        if move is not None and last and box and state=='matched':
            relative=[round(box[j]-last[j]-move[j],3) for j in (0,1)]
        rows.append(dict(frame=i,box=box,state=state,background_px=move,relative_px=relative))
        last=box;prev=img
    return rows

def context(src,num):
    root,d=read(src)
    if not 1<=int(num)<=len(d['shots']):raise ValueError('Unknown shot')
    s=d['shots'][int(num)-1];file=root/s['src'];fps=d.get('fps',30)
    if s.get('speed',1)!=1 or s.get('time_map'):raise ValueError('Track normal-speed source first')
    stream=next(v for v in info(file)['streams'] if v['codec_type']=='video')
    w,h=stream['width'],stream['height']
    n=round(s['seconds']*fps)
    if n<2 or n>3600:raise ValueError('Use a shot with 2–3600 frames')
    return file,dict(file=stamp(file),id=s['id'],start=s.get('in',0),frames=n,fps=fps,size=[w,h])

def trace(src,num,x,y,width,height,fixes=None):
    file,ctx=context(src,num)
    W,H=ctx['size'];scale=min(1,800/max(W,H));w,h=round(W*scale),round(H*scale)
    seeds={0:[int(x),int(y),int(width),int(height)]}
    if fixes:
        for i,*box in json.loads(Path(fixes).read_text()):
            if not isinstance(i,int) or not 0<=i<ctx['frames'] or len(box)!=4:raise ValueError('Use [frame,x,y,width,height] corrections')
            seeds[i]=box
    out=cache(['trace',ctx,stamp(__file__),sorted(seeds.items())],'.track.json')
    if not out.exists():
        scaled={i:[round(z*k) for z,k in zip(box,[w/W,h/H,w/W,h/H])] for i,box in seeds.items()}
        cmd=['ffmpeg','-v','error','-threads','2','-ss',str(ctx['start']),'-i',str(file),'-an','-vf',f"fps={ctx['fps']},scale={w}:{h}",'-frames:v',str(ctx['frames']),'-pix_fmt','gray','-f','rawvideo','-']
        with subprocess.Popen(cmd,stdout=subprocess.PIPE) as proc:
            def frames():
                for _ in range(ctx['frames']):
                    block=proc.stdout.read(w*h)
                    if len(block)<w*h:raise ValueError('Source shorter than shot')
                    yield np.frombuffer(block,np.uint8).reshape(h,w)
            try:rows=analyze(frames(),scaled)
            finally:proc.stdout.close()
            if proc.wait():raise ValueError('Frame decoding failed')
        if stamp(file)!=ctx['file']:raise ValueError('Source changed')
        with tempfile.NamedTemporaryFile(dir=out.parent,mode='w',delete=False) as f:
            json.dump(dict(context=ctx,proxy=[w,h],rows=rows),f)
        Path(f.name).replace(out)
    rows=json.loads(out.read_text())['rows']
    bad=[r['frame'] for r in rows if not r['box']]
    return dict(track=str(out),missing=len(bad),first_gaps=bad[:12],reacquired=[r['frame'] for r in rows if r['state']=='reacquired'][:12],background_unresolved=sum(r['background_px'] is None for r in rows[1:]),units='proxy pixels, dominant background translation only')

def apply(src,out,num,track,mode):
    _,ctx=context(src,num)
    _,d=derive(src,out);s=d['shots'][int(num)-1]
    tr=json.loads(Path(track).read_text());rows=tr['rows']
    if tr['context']!=ctx or len(rows)!=ctx['frames']:raise ValueError('Wrong source, shot or time range')
    if any(not r['box'] for r in rows):raise ValueError('Unresolved frames. Add explicit correction boxes or split the shot.')
    if any(s.get(k) for k in ('masks','blur','focus_keys','mirror','tracked_attachment')):raise ValueError('Start from an untracked, unmirrored version')
    w,h=tr['proxy'];fps=ctx['fps']
    boxes=np.array([r['box'] for r in rows],float)
    if not np.isfinite(boxes).all() or (boxes<0).any() or (boxes[:,2:]<=0).any() or (boxes[:,:2]+boxes[:,2:]>[w,h]).any():raise ValueError('Invalid track')
    if mode=='portrait':
        if len(d['shots'])!=1 or w<=h*9/16:raise ValueError('Use one landscape shot')
        crop=h*9/16
        if max(boxes[:,2])>crop:raise ValueError('Subject does not fit the crop')
        lo=np.maximum(0,boxes[:,0]+boxes[:,2]-crop)
        hi=np.minimum(w-crop,boxes[:,0])
        centers=boxes[:,0]+boxes[:,2]/2-crop/2
        values=np.clip([np.median(centers[max(0,i-3):i+4]) for i in range(len(rows))],lo,hi)
        keys={0,len(rows)-1}
        while True:
            idx=sorted(keys)
            fit=np.interp(np.arange(len(rows)),idx,values[idx])
            errors=np.abs(fit-values)+w*((fit<lo-.01)|(fit>hi+.01))
            if errors.max()<=max(1,w*.005):break
            keys.add(int(errors.argmax()))
            if len(keys)>60:raise ValueError('Too much motion. Split the shot for review.')
        s['focus_keys']=[[i/fps,float(values[i]/(w-crop))] for i in sorted(keys)]
        d['size']=[1080,1920]
    elif mode=='cover':
        if abs(d['size'][0]/d['size'][1]-w/h)>.005:raise ValueError('Cover requires uncropped source aspect')
        masks=[]
        stride=max(2,math.ceil(len(rows)/100))
        for a in range(0,len(rows),stride):
            block=boxes[a:a+stride]
            left,top=np.maximum(0,block[:,:2].min(0)-3)/[w,h]
            right,bottom=np.minimum([w,h],(block[:,:2]+block[:,2:]).max(0)+3)/[w,h]
            masks.append(dict(rect=[left,top,right-left,bottom-top],range=[a/fps,min(a+stride,len(rows))/fps]))
        s['masks']=masks
    else:raise ValueError('Choose portrait or cover')
    write(out,d)
