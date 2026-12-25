"""A rotating strand study with perspective, depth shading and emissive particles."""
import math
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageChops,ImageColor
from render_design import render,label,ease,settings as cfg

N=1080
rng=np.random.default_rng(41)
u=np.linspace(-880,880,8600)
spread=rng.normal(size=(3,len(u)))
sides=rng.integers(0,2,len(u))
accent=ImageColor.getrgb(cfg['accent'])
stars=rng.uniform(0,N,(550,3))

def frame(t):
    im=Image.new('RGB',(N,N),'#090a19')
    d=ImageDraw.Draw(im)
    for x,y,z in stars:
        b=int(z/13)
        d.point(((x+t*z*.1)%N,y),(b,b,b+30))
    # Rotate around the strand axis before tilting it onto the page.
    open_amt=ease((t-.02)/.48)
    tilt=.52+.37*ease(t)
    s,c=math.sin(tilt),math.cos(tilt)
    def project(v,side,jitter=0):
        angle=v*.012+t*6+side*math.pi
        radius=181+33*np.sin(v*.008-7*t)
        x=radius*np.sin(angle)
        z=radius*np.cos(angle)
        if jitter:
            chaos=(1-open_amt)*168+12+17*(np.sin(angle*4)**4)
            x+=spread[0]*chaos
            z+=spread[1]*chaos
            v=v+spread[2]*chaos
        zoom=(1.45-.47*open_amt)*1100/(1100-z)
        return 540-zoom*(x*c+v*s),510+zoom*(v*c-x*s),z
    bars=np.arange(-890,890,24)
    for a,b in zip(zip(*project(bars,0)),zip(*project(bars,1))):
        k=int(open_amt*60)
        d.line([a[:2],b[:2]],(k//2,k,k+25),2)
    cloud=Image.new('RGB',im.size)
    dots=ImageDraw.Draw(cloud)
    x,y,z=project(u,sides,True)
    cols=np.where(sides[:,None],accent,(104,148,255))
    bright=np.clip((z+260)/400,.11,1)
    cols=(cols*bright[:,None]).astype('uint8').tolist()
    for i in np.argsort(z):
        if 0<=x[i]<N and 0<=y[i]<N:
            dots.circle((x[i],y[i]),.6+bright[i]*1.95,tuple(cols[i]))
    glow=cloud.resize((270,270)).filter(ImageFilter.GaussianBlur(5)).resize(im.size)
    im=ImageChops.add(im,ImageChops.add(cloud,glow))
    d=ImageDraw.Draw(im)
    white='#f5f5ff'
    for x0 in (53,1027):
        for y0 in (53,1027):
            d.line((x0-10,y0,x0+10,y0),white,2)
            d.line((x0,y0-10,x0,y0+10),white,2)
    label(d,(83,94),cfg['subtitle'],22,accent,'SansMono','lm',420)
    label(d,(72,185),cfg['title'],128,white,'Sans-Bold','lm',434)
    label(d,(998,927),'FIG.  03',24,white,'SansMono','rm')
    label(d,(998,973),'DOUBLE STRAND',19,accent,'SansMono','rm')
    for i in range(52):
        h=26 if i%5==0 else 10
        d.line((600+i*8,858,600+i*8,858+h),accent if i<=t*51 else '#4c5069',2)
    return im

if __name__=='__main__':
    render(frame)
