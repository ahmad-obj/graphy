"""Travel print with independent mountain planes, flocks and a moving reflection."""
import math
import numpy as np
from PIL import Image, ImageDraw
from render_design import label, render, settings as cfg, ease

W,H=900,1350
paper='#f7e9c7'
ink='#102e36'
rng=np.random.default_rng(83)
grain=rng.normal(0,6,(H,W,1)).astype('int16')
ridges=[]
for i in range(6):
    z=np.arange(2048)
    curve=sum(rng.normal(size=1)[0]*0.4*period*np.sin(z/period+rng.uniform(0,6))
              for period in (114,70,34,16,8,4,2))
    ridges.append(curve+rng.normal(0,1.6,len(z)))
trees=[(rng.uniform(-20,920),rng.uniform(35,190)) for _ in range(90)]

def frame(t):
    im=Image.new('RGB',(W,H),paper)
    d=ImageDraw.Draw(im)
    sx,sy=524,773-208*ease(t/.8)
    d.circle((sx,sy),211,cfg['accent'])
    # Cut ridges from the same paper and translate each at a different rate.
    for i,c in enumerate(('#f6bd74','#e77949','#b74132','#337679','#135059',ink)):
        offset=int(420+(t-.5)*(36+i*90))
        profile=ridges[i][offset:offset+W]
        path=[]
        for x in range(W):
            slope=(x-450)*(.24 if i%2==0 else -.27)
            path.append((x,round(635+i*86+slope+profile[x])))
        d.polygon(path+[(W,H),(0,H)],c)
        if i==4:
            for k in range(104):
                y=937+k*2
                center=556+53*math.sin(k*.044+2*t)
                width=(k+4)*1.55*(1+math.sin(k*3+9*t)*.3)
                d.line((center-width,y,center+width,y),'#f7b866' if k%4 else paper,2)
        if i==5:
            for x,h in trees:
                x=int((x-106*t)%900)
                h=h*(.3+abs(x-450)/450)
                y=path[x][1]+20
                d.line((x,y,x,y-h),ink,3)
                for j in range(9):
                    b=y-h+h*(.16+j*.1)
                    w=h*(.024+.012*j)
                    d.polygon([(x-w,b),(x,b-h*.25),(x+w,b)],ink)
    for i in range(11):
        x=50+720*t+i*33
        y=477-92*t+math.sin(i*5)*39+abs(i-5)*12
        a=8+5*math.sin(i)
        flap=math.sin(t*36+i)*a
        d.line([(x-a,y-flap),(x-a*.4,y-flap*.7-2),(x,y),(x+a*.5,y-flap*.7-2),(x+a,y-flap)],ink,3)
    label(d,(450,178+46*(1-ease(t/.25))),cfg['title'],218,ink,'Serif',limit=750)
    label(d,(450,325),cfg['subtitle'],21,ink,'SansMono',limit=590)
    d.rectangle((0,0,W-1,H-1),outline=paper,width=34)
    d.rectangle((33,33,W-34,H-34),outline=ink,width=2)
    label(d,(78,83),'V O L .   0 4',16,ink,'Sans','lm')
    label(d,(820,83),'F I E L D   N O T E S',16,ink,'Sans','rm')
    d.line((80,1216,820,1216),paper,2)
    label(d,(80,1260),'NORTH RANGE',22,paper,'SansMono','lm')
    label(d,(820,1260),'35° 21′ N    /    138° 43′ E',18,paper,'SansMono','rm')
    return Image.fromarray(np.clip(np.asarray(im)+grain,0,255).astype('uint8'))

if __name__=='__main__':
    render(frame)
