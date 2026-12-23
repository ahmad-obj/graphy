import numpy as np,json,tempfile,subprocess as sp
from pathlib import Path
from tracking import analyze,trace,apply
from editor import save,render
rng=np.random.default_rng(22)
bg=rng.integers(30,180,(180,320),dtype=np.uint8)
patch=rng.integers(10,255,(20,24),dtype=np.uint8)
def frame(i,pan=2,missing=False,double=False):
    im=np.roll(bg,pan*i,axis=1)
    x=28+i*(pan+3)
    if not missing:im[75:95,x:x+24]=patch
    if double:im[35:55,260:284]=patch
    return im
seed={0:[28,75,24,20]}
for pan in (0,2):
    rows=analyze([frame(i,pan,12<=i<=16,i==26) for i in range(36)],seed)
    assert all(r['relative_px'] and abs(r['relative_px'][0]-3)<1 and abs(r['background_px'][0]-pan)<1 for r in rows[1:11])
    assert all(r['box'] is None for r in rows[12:18]) and rows[18]['state']=='reacquired'
    assert rows[26]['state']=='ambiguous'
    assert analyze([frame(0),np.zeros_like(bg)],seed)[1]['background_px'] is None
print('PASS stationary and moving background, independent travel, loss, return, lookalike and blank')
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);edit=p/'edit.json';fix=p/'fix.json'
    frames=[frame(i,double=i==21) for i in range(36)]
    sp.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','gray','-s','320x180','-r','24','-i','-','-c:v','ffv1',p/'v.mkv'],input=np.array(frames).tobytes(),check=True)
    save(edit,dict(fps=24,size=[320,180],shots=[dict(src='v.mkv',seconds=1.5)]))
    result=trace(edit,1,*seed[0]);assert result['missing']>=1
    try:apply(edit,p/'bad.json',1,result['track'],'cover')
    except ValueError:pass
    else:raise AssertionError('Ambiguous match applied')
    save(fix,[[21,133,75,24,20]])
    result=trace(edit,1,*seed[0],fix);assert not result['missing']
    for mode in ('cover','portrait'):
        out=p/(mode+'.json')
        apply(edit,out,1,result['track'],mode)
        if mode=='portrait':
            d=json.loads(out.read_text());d['size']=[180,320];save(out,d)
        video=render(out,False)
        buf=sp.check_output(['ffmpeg','-v','error','-i',video,'-f','rawvideo','-pix_fmt','gray','-'])
        v=np.frombuffer(buf,np.uint8).reshape(36,*([180,320] if mode=='cover' else [320,180]))
        if mode=='cover':
            assert max(v[i,76:94,29+i*5:51+i*5].mean() for i in range(36))<8
        else:
            # Patch has distinctly higher spatial contrast than background.
            assert min(v[i,140:158,73:109].std() for i in range(4,32))>41
        print('PASS',mode,'encoded crop/cover check')
