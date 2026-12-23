import json,tempfile,subprocess,shutil
from pathlib import Path
from PIL import Image,ImageDraw
import numpy as np
from editor import ff,render,save
from checks import preflight
from composite import layer
from changes import manifest
def picture(movie,t,w,h):
    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',movie,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-'])
    return np.frombuffer(data,np.uint8).reshape(h,w,3).astype(int)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);edit=p/'edit.json';logo=p/'art.png';config=p/'config.json';styled=p/'layers.json'
    ff('-f','lavfi','-i','color=black:s=320x180:r=30:d=3','-f','lavfi','-i','sine=f=333:d=3','-c:v','libx264','-c:a','aac',p/'base.mp4')
    save(edit,dict(fps=30,size=[320,180],shots=[dict(src='base.mp4',seconds=3)]))
    def draw(fill):
        im=Image.new('RGBA',(100,100),(0,0,0,0))
        ImageDraw.Draw(im).rectangle([10,30,90,70],fill=fill);im.save(logo)
    draw('red')
    save(config,dict(at=.5,seconds=2,width=.25,fade_in=.25,fade_out=.25,keys=[[0,.25,.5,0],[1,.5,.5,90],[2,.75,.5,180]]))
    layer(edit,styled,1,logo,config)
    assert not preflight(styled)['issues']
    manifest(styled,p/'ids.json');assert 'art.png' in json.loads((p/'ids.json').read_text())
    master=render(styled,False)
    for t,x in [(.25,None),(1,120),(1.5,160),(2,200),(2.75,None)]:
        f=picture(master,t,320,180)
        ys,xs=np.where(f[:,:,0]>140)
        if x is None:assert not len(xs);continue
        assert abs(xs.mean()-x)<3 and abs(ys.mean()-90)<3
        if t==1.5:assert np.ptp(ys)>1.6*np.ptp(xs)
    assert 40<picture(master,.6,320,180)[90,88,0]<170
    print('PASS alpha, translation, rotation, fade, timing, asset manifest')
    prior=render(styled,True);draw('blue')
    after=render(styled,True)
    assert picture(prior,1.5,540,304)[152,270,0]>200 and picture(after,1.5,540,304)[152,270,2]>200
    print('PASS preview invalidation after overlay replacement')
    key=p/'key.png';img=Image.new('RGB',(80,80),'lime');ImageDraw.Draw(img).rectangle([25,25,55,55],fill='white');img.save(key)
    save(config,dict(at=0,seconds=3,width=.25,keys=[[0,.25,.5,0]],key_green=True))
    layer(styled,p/'two.json',1,key,config)
    d=json.loads((p/'two.json').read_text());d['shots'][0]['mute']=True;save(p/'mute.json',d)
    f=picture(render(p/'mute.json',False),1.5,320,180)
    assert f[90,80].min()>190 and f[65,55].max()<35 and f[90,160,2]>190
    print('PASS multiple layers, keyed green and silent source path')

    ff('-loop',1,'-i',logo,'-t',1,'-r',30,'-c:v','qtrle','-pix_fmt','argb',p/'alpha.mov')
    save(config,dict(at=1,seconds=1,width=.25,keys=[[0,.5,.5,0]]))
    layer(edit,p/'film.json',1,p/'alpha.mov',config)
    film=render(p/'film.json',False)
    v=picture(film,1.5,320,180)
    assert v[90,160,2]>195 and v[60,160].max()<30 and picture(film,2.25,320,180).max()<35
    from checks import sync
    from finishing_audio import decode
    signal=decode(film)
    assert abs(signal).max()>.03 and len(signal)>=143950
    print('PASS transparent moving-media input, time bounds and original audio present')
