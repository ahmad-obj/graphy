import json,tempfile
from pathlib import Path
import numpy as np
import soundfile as sf
from editor import render,save,ff
from finishing_audio import soften,spot,decode
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    rate=48000
    t=np.arange(rate*3)/rate
    x=.15*np.sin(2*np.pi*40*t)+.1*np.sin(2*np.pi*1200*t)
    sf.write(p/'raw.wav',x,rate)
    save(p/'events.json',[[.3,.8,'plosive',120],[1.2,1.8,'breath',6]])
    soften(p/'raw.wav',p/'out.wav',p/'events.json')
    a,b=[decode(p/k)[:,0] for k in ('raw.wav','out.wav')]
    assert len(a)==len(b) and abs(a[(t<.3)|(t>1.8)]-b[(t<.3)|(t>1.8)]).max()<1e-6
    def change(freq,start):
        pick=(t>=start)&(t<start+.25)
        def amp(s):return abs(np.mean(s[pick]*np.exp(-2j*np.pi*freq*t[pick])))
        return 20*np.log10(amp(b)/amp(a))
    values=[change(40,.4),change(1200,.4),change(1200,1.3)]
    assert values[0]<-30 and abs(values[1])<.1 and abs(values[2]+6)<.02
    print('PASS plosive LF, upper band, breath gain in dB',np.round(values,2))
    sf.write(p/'contact.wav',.4*np.exp(-((t[:12000]-.08)/.002)**2)*np.sin(2*np.pi*1200*t[:12000]),rate)
    ff('-f','lavfi','-i','color=s=320x180:r=30:d=3','-c:v','libx264',p/'base.mp4')
    save(p/'edit.json',dict(size=[320,180],fps=30,shots=[dict(src='base.mp4',seconds=3,mute=True)]))
    cues=[dict(src='contact.wav',frame=i,contact=.08,offset_ms=m,label='impact') for i,m in [(15,-40),(45,0),(75,60)]]
    save(p/'cues.json',cues)
    spot(p/'edit.json',p/'mix.json',p/'cues.json')
    out=decode(render(p/'mix.json',False))[:rate*3,0]
    peaks=np.argmax(abs(out.reshape(3,-1)),axis=1)/rate
    assert max(abs(peaks-[.46,.5,.56]))<.002 and abs(out[rate:rate+12000]).max()<.0001
    print('PASS encoded offsets in ms',np.round((peaks-.5)*1000,2),'quiet gap')
    for fn,rows in [('events',[[0,.4,'breath',6],[.3,.6,'breath',3]]),('cues',[dict(cues[0],frame=0)])]:
        save(p/(fn+'.json'),rows)
        try:
            if fn=='events':soften(p/'raw.wav',p/'bad.wav',p/'events.json')
            else:spot(p/'edit.json',p/'bad.json',p/'cues.json')
        except ValueError:pass
        else:raise AssertionError('Invalid event accepted')
    print('PASS rejected overlaps and missing pickup handles')
