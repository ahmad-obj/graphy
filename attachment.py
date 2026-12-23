"""Bake a transparent, tracked still with explicit foreground holdouts."""
import json,subprocess,tempfile
from pathlib import Path
import cv2
import numpy as np
from tracking import context
from changes import shot
from composite import validate
from timeline import write

def attach(src,out,num,track,art,config):
    root,d,s=shot(src,out,num)
    _,ctx=context(src,num)
    W,H=d['size']
    if abs(W/H-ctx['size'][0]/ctx['size'][1])>.001 or any(s.get(k) for k in ('mirror','blur','masks','focus_keys')):
        raise ValueError('Attach to an uncropped, unmirrored shot without protective masks')
    tr=json.loads(Path(track).read_text())
    n,fps=ctx['frames'],ctx['fps']
    if tr['context']!=ctx or len(tr['rows'])!=n:
        raise ValueError('Track belongs to a different shot')
    w,h=tr['proxy']
    cfg=json.loads(Path(config).read_text())
    if set(cfg)-{'width','offset','foreground','feather','hide'}:
        raise ValueError('Unknown attachment setting')
    width=cfg['width']
    dx,dy=cfg.get('offset',[0,0])
    blur=cfg.get('feather',0)
    if not .001<=width<=1 or not 0<=blur<=30 or not max(abs(dx),abs(dy))<=1:
        raise ValueError('Check width, offset and feather')
    hide=set()
    for a,b in cfg.get('hide',[]):
        if not 0<=a<b<=n:raise ValueError('Invalid hidden interval')
        hide.update(range(a,b))
    keys=cfg.get('foreground',[])
    if keys:
        times=[k[0] for k in keys]
        points=np.asarray([k[1] for k in keys],float)
        if (any(type(i)!=int or not 0<=i<n for i in times) or times!=sorted(set(times))
            or points.ndim!=3 or points.shape[2]!=2 or points.shape[1]<3 or not np.all((points>=0)&(points<=1))):
            raise ValueError('Use increasing frame numbers and matching normalized polygon vertices')
        points*= [W,H]
    artdata=cv2.imread(str(art),cv2.IMREAD_UNCHANGED)
    if artdata is None or artdata.ndim!=3 or artdata.shape[2]!=4 or artdata.dtype!=np.uint8:
        raise ValueError('Supply 8-bit transparent RGBA artwork')
    aw=max(1,round(W*width))
    ah=max(1,round(artdata.shape[0]*aw/artdata.shape[1]))
    if ah>H*3:raise ValueError('Artwork too tall for canvas')
    # Resample in premultiplied space, return straight alpha for the timeline.
    rgba=artdata.astype(np.float32)
    rgba[:,:,:3]*=rgba[:,:,3:]/255
    rgba=cv2.resize(rgba,(aw,ah),interpolation=cv2.INTER_AREA)
    rgba[:,:,:3]*=255/np.maximum(rgba[:,:,3:],1e-6)
    artdata=np.clip(np.rint(rgba),0,255).astype(np.uint8)
    dest=Path(out).resolve().with_suffix('.attachment.mov')
    if dest.exists():raise ValueError('Choose a new output name')
    missing=[]
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        movie=Path(tmp)/'layer.mov'
        cmd=['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','bgra','-s',f'{W}x{H}','-r',str(fps),'-i','-','-c:v','qtrle','-pix_fmt','argb',str(movie)]
        with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
            for i,r in enumerate(tr['rows']):
                if r['frame']!=i:raise ValueError('Track frame order changed')
                canvas=np.zeros((H,W,4),np.uint8)
                if not r['box']:missing.append(i)
                elif i not in hide:
                    x,y,bw,bh=r['box']
                    if not (0<=x<x+bw<=w and 0<=y<y+bh<=h):raise ValueError('Invalid track box')
                    left=round(((x+bw/2)/w+dx)*W-aw/2)
                    top=round(((y+bh/2)/h+dy)*H-ah/2)
                    a,b,c,e=max(left,0),max(top,0),min(W,left+aw),min(H,top+ah)
                    if c>a and e>b:
                        crop=canvas[b:e,a:c]
                        crop[:]=artdata[b-top:e-top,a-left:c-left]
                        if keys:
                            j=int(np.searchsorted(times,i))
                            poly=points[0] if j==0 else points[-1] if j==len(keys) else points[j-1]+(points[j]-points[j-1])*(i-times[j-1])/(times[j]-times[j-1])
                            pad=int(np.ceil(blur*4))+1
                            mask=np.zeros((e-b+2*pad,c-a+2*pad),np.uint8)
                            cv2.fillPoly(mask,[np.rint(poly-[a,b]+pad).astype(np.int32)],255)
                            if blur:mask=cv2.GaussianBlur(mask,(0,0),blur)
                            crop[:,:,3]=np.rint(crop[:,:,3]*(1-mask[pad:-pad,pad:-pad]/255))
                proc.stdin.write(canvas.tobytes())
            proc.stdin.close()
            if proc.wait():raise ValueError('Alpha encode failed')
        if len(set(missing)|hide)==n:raise ValueError('No visible track frames')
        item=dict(src=dest.name,width=1,seconds=min(s['seconds'],n/fps),keys=[[0,.5,.5,0]])
        validate(item,movie,s['seconds'],fps)
        s.setdefault('layers',[]).append(item)
        s['tracked_attachment']=True
        dest.hardlink_to(movie)
        try:write(out,d)
        except Exception:
            dest.unlink()
            raise
    return dict(hidden=len(hide|set(missing)),missing=len(missing),first_gaps=missing[:12],asset=dest.name)
