"""Editable shot-local overlays. Asset paths stay separate from filter expressions."""
import json,math,os
from pathlib import Path
from editor import video_duration
from changes import shot
from timeline import write
from mix import expression

STILLS={'.png','.webp','.jpg','.jpeg'}
def validate(layer,file,seconds,fps):
    allowed={'src','at','in','seconds','width','opacity','fade_in','fade_out','keys','key_green'}
    if set(layer)-allowed:raise ValueError('Unknown layer setting')
    def check(v,lo,hi):
        if type(v) not in (int,float) or not lo<=v<=hi:raise ValueError('Layer control outside range')
    if not file.is_file():raise ValueError('Missing overlay asset')
    at=layer.get('at',0);length=layer['seconds'];trim=layer.get('in',0)
    check(at,0,seconds);check(length,1/fps,seconds-at+1e-7);check(trim,0,86400)
    check(layer.get('opacity',1),0,1);check(layer['width'],.01,2)
    check(layer.get('fade_in',0),0,length);check(layer.get('fade_out',0),0,length-layer.get('fade_in',0)+1e-7)
    if not isinstance(layer.get('key_green',False),bool):raise ValueError('key_green must be a boolean')
    keys=layer['keys']
    if not isinstance(keys,list) or not 1<=len(keys)<=32 or any(not isinstance(k,list) or len(k)!=4 for k in keys) or keys[0][0]!=0:raise ValueError('Supply 1–32 local [time,x,y,angle] keys starting at zero')
    last=-1
    for t,x,y,angle in keys:
        check(t,0,length);check(x,-1,2);check(y,-1,2);check(angle,-3600,3600)
        if t<=last:raise ValueError('Layer keys must increase')
        last=t
    if file.suffix.lower() in STILLS:
        if trim:raise ValueError('No trim on still images')
    elif trim+length>video_duration(file)+.02:raise ValueError('Layer ends beyond source')

def layer(src,out,num,asset,config):
    root,d,s=shot(src,out,num)
    item=json.loads(Path(config).read_text())
    item['src']=os.path.relpath(asset,root)
    validate(item,Path(asset),s['seconds'],d.get('fps',30))
    if s.get('masks') or s.get('blur'):raise ValueError('Flatten protective masks before layering')
    s.setdefault('layers',[]).append(item)
    write(out,d)

def graph(root,items,base,first,width,fps,seconds):
    inputs=[];chain=['[0:v]'+','.join(base)+',format=yuv444p[base0]']
    for i,l in enumerate(items):
        asset=root/l['src'];validate(l,asset,seconds,fps)
        start=l.get('at',0);length=l['seconds'];end=start+length
        if asset.suffix.lower() in STILLS:inputs+=['-loop',1,'-framerate',fps]
        else:inputs+=['-ss',l.get('in',0)]
        inputs+=['-t',length,'-i',asset]
        params=[f'fps={fps}','setpts=PTS-STARTPTS',f"scale={max(2,round(width*l['width']))}:-1:flags=lanczos",'setsar=1','format=rgba']
        if l.get('key_green'):params.append('colorkey=0x00FF00:0.22:0.075')
        keys=l['keys']
        if any(k[3] for k in keys):
            angle=expression([[k[0],k[3]] for k in keys])
            params.append(f"rotate='({angle})*PI/180':ow='ceil(hypot(iw,ih))':oh='ceil(hypot(iw,ih))':c=none")
        params.append(f"colorchannelmixer=aa={l.get('opacity',1)}")
        if l.get('fade_in'):params.append(f"fade=t=in:st=0:d={l['fade_in']}:alpha=1")
        if l.get('fade_out'):params.append(f"fade=t=out:st={length-l['fade_out']}:d={l['fade_out']}:alpha=1")
        params.append(f'setpts=PTS+{round(start*fps)}/({fps}*TB)')
        chain.append(f'[{first+i}:v]'+','.join(params)+f'[layer{i}]')
        x,y=[expression([[k[0],k[j]] for k in keys],f'(t-{start})') for j in [1,2]]
        chain.append(f"[base{i}][layer{i}]overlay=x='W*({x})-w/2':y='H*({y})-h/2':format=yuv444:alpha=straight:eof_action=pass:repeatlast=0:enable='gte(t,{start})*lt(t,{end})'[base{i+1}]")
    chain.append(f'[base{len(items)}]format=yuv420p[composite]')
    return inputs,['-filter_complex_threads',2,'-filter_complex',';'.join(chain),'-map','[composite]']
