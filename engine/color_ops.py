"""Compare SDR source patches. The operator chooses equivalent content."""
import json,math,subprocess
from pathlib import Path
import numpy as np
from editor import run,video_duration,stamp,cache,save
from changes import shot
from timeline import write

def metadata(file):
    key=cache(['color-tags-v2',stamp(file)],'.json')
    if key.is_file():return json.loads(key.read_text())
    props=json.loads(run('ffprobe','-v','error','-select_streams','v:0','-show_entries','stream=color_space,color_primaries,color_transfer,color_range,pix_fmt','-of','json',file))['streams'][0]
    reject=props.get('color_space') in ('bt2020nc','bt2020c') or props.get('color_transfer') in ('smpte2084','arib-std-b67','log100','log316') or props.get('color_primaries') in ('bt2020','smpte432','smpte431')
    status='external color management required' if reject else 'unknown, confirm SDR' if not all(props.get(k) for k in ('color_primaries','color_space','color_transfer','color_range')) else 'tagged'
    result=dict(tags=props,status=status,unsupported=reject)
    save(key,result)
    return result

def measure(file,at,roi):
    at=float(at)
    if not 0<=at<video_duration(file):raise ValueError('Choose a source time inside the video')
    x,y,w,h=map(float,roi.split(','))
    if not (0<=x<x+w<=1 and 0<=y<y+h<=1 and min(w,h)>=.03):raise ValueError('Use normalized x,y,width,height')
    buf=subprocess.check_output(['ffmpeg','-v','error','-ss',str(at),'-i',str(file),'-frames:v','1','-vf','scale=256:144','-pix_fmt','rgb24','-f','rawvideo','-'])
    rgb=np.frombuffer(buf,np.uint8).reshape(144,256,3)[round(y*144):round((y+h)*144),round(x*256):round((x+w)*256)]
    lum=rgb@[.2126,.7152,.0722]
    return dict(**metadata(file),rgb_mean=np.round(rgb.mean(axis=(0,1)),2).tolist(),
                luma_p05_p50_p95=np.round(np.percentile(lum,[5,50,95]),2).tolist(),
                near_limits_pct=round(float(np.mean((lum<=3)|(lum>=252))*100),2))

def compare(ref,at,file,time,roi='0,0,1,1',other=None):
    a=measure(ref,at,roi);b=measure(file,time,other or roi)
    report=dict(reference=a,candidate=b,review='Compare equivalent patches only. Encoded RGB proxy, no color conversion guarantee.')
    if a['unsupported'] or b['unsupported'] or a['tags']!=b['tags']:return dict(report,advice='Verify and normalize both sources before matching')
    delta=np.array(a['rgb_mean'])-b['rgb_mean']
    offset=float(np.mean(delta))/255
    return dict(report,approx_brightness=round(float(np.clip(offset,-.12,.12)),4),rgb_delta=delta.round(2).tolist())

def filters(grade):
    if isinstance(grade,str):return {'warm':'colorbalance=rs=.06:bs=-.05','mono':'hue=s=0','punch':'eq=contrast=1.1:saturation=1.14'}[grade]
    if set(grade)!={'brightness','contrast','saturation','warmth'}:raise ValueError('Invalid grade settings')
    b,c,s,w=[float(grade[k]) for k in ('brightness','contrast','saturation','warmth')]
    if not (-.2<=b<=.2 and .5<=c<=1.5 and 0<=s<=2 and -.2<=w<=.2):raise ValueError('Outside grade limits')
    return f'eq=brightness={b}:contrast={c}:saturation={s},colorbalance=rm={w}:bm={-w}:pl=1'

def grade(src,out,num,brightness,contrast=1,saturation=1,warmth=0):
    root,d,s=shot(src,out,num)
    tags=metadata(root/s['src'])
    if tags['unsupported']:raise ValueError(tags['status'])
    value=dict(brightness=float(brightness),contrast=float(contrast),saturation=float(saturation),warmth=float(warmth))
    filters(value);s['grade']=value
    write(out,d)
    return tags
