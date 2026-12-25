"""A radial dial assembled from a machined case, sunburst face and swept hands."""
import math
import numpy as np
from PIL import Image, ImageDraw
from render_design import render, ease, label, settings as cfg

W,H = 1600,900
y,x = np.ogrid[:H,:W]
x,y = x.astype('f'),y.astype('f')
grain = np.random.default_rng(82).normal(0,1.9,(H,W)).astype('f')

def frame(t):
    # Rack out from a macro detail, then settle into a catalogue lock-up.
    pull = ease((t-.16)/.48)
    R = 1060 - 700*pull - 34*t
    cx,cy = 880+248*pull,1040-590*pull
    u,v = (x-cx)/R,(y-cy)/R
    r,a = np.hypot(u,v),np.arctan2(v,u)
    light = a + .8 - 2.8*t
    spec = (.5+.5*np.cos(2*light))**9
    glint = (.5+.5*np.cos(5*light+1))**30
    metal = 55+134*spec+93*glint+32*np.sin(light*7)+grain*2
    base = 7+16*np.exp(-((u+.48)**2+(v+.83)**2)*.7)
    dial = 10+(14+21*spec+5*np.cos(a*610)+grain)*(.55+.45*r)+6*np.sin(light*3)
    rgb = np.stack([base*.7,base,base*1.15],axis=2)
    def ring(lo,hi,value,tint=(.99,1,1.02)):
        mask=(r>=lo)&(r<hi)
        rgb[mask]=value[mask,None]*tint
    ring(.885,1,metal*(.72+.23*np.cos((1-r)*64)))
    ring(.987,.996,metal+64)
    ring(.915,.977,metal*.79+19*np.sin(a*380))
    ring(.901,.912,metal+52)
    ring(0,.884,dial,(.45,1.52,1.6))
    ring(.778,.882,dial*.32,(.6,1.4,1.5))
    ring(.772,.775,metal)
    ring(.55,.552,metal*.6)
    im=Image.fromarray(np.clip(rgb+grain[:,:,None],0,255).astype('uint8'))
    d=ImageDraw.Draw(im)
    def pt(angle,rad,side=0):
        s,c=math.sin(angle),math.cos(angle)
        return cx+R*(rad*s+side*c),cy+R*(-rad*c+side*s)
    def hand(angle,start,end,width,ink):
        for k,color in [(-1,ink[0]),(1,ink[1])]:
            d.polygon([pt(angle,start),pt(angle,start,k*width),pt(angle,end-.045,k*width*.6),pt(angle,end)],color)
    for i in range(300):
        angle=i*math.tau/300
        big=i%5==0
        d.line([pt(angle,.858),pt(angle,.807 if big else .84)],'#cfdfd8' if big else '#688484',max(1,int(R*(.006 if big else .002))))
        if i%25==0:
            hand(angle,.61,.753,.023,('#899698','#fbf4df'))
            if i%75==0:
                label(d,pt(angle,.47),str(i//25 or 12),int(R*.093),'#efe9d9','Serif')
    label(d,(cx,cy-R*.27),cfg['title'],int(.055*R),'#fcf4dd','Serif',limit=.58*R)
    label(d,(cx,cy+R*.3),'2 4   J E W E L S',int(.026*R),'#d1c9ab')
    for angle,length in [(-1.03,.52),(1.02,.71)]:
        hand(angle,-.09,length,.032,('#849594','#fff9e6'))
    sec=math.tau*(.49+.1*t-.24*(1-ease(t/.52)))
    d.line([pt(sec,-.18),pt(sec,.85)],cfg['accent'],max(2,int(R*.007)))
    for rad,color in [(.045,'#d9e4dd'),(.03,'#121920'),(.013,cfg['accent'])]:
        d.circle((cx,cy),R*rad,color)
    reveal=ease((t-.41)/.27)
    if reveal:
        ink=tuple(int(c*reveal) for c in (246,239,219))
        label(d,(105,342),cfg['subtitle'],20,ink,'SansMono','lm',550)
        label(d,(98,443+35*(1-reveal)),cfg['title'],106,ink,'Serif','lm',604)
        d.rectangle((105,531,105+590*reveal,533),cfg['accent'])
        label(d,(105,584),'S W E E P    /    3 6 0 °',16,ink,'Sans','lm')
    return im

if __name__=='__main__':
    render(frame)
