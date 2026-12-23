import numpy as np,cv2,tempfile,subprocess as sp,json
from pathlib import Path
import soundfile as sf
from editor import render,save,ff,duration
from picture_ops import ripple,stabilize
from checks import preflight,sync
from finishing_audio import decode
def jitter(path):
    frames=np.frombuffer(sp.check_output(['ffmpeg','-v','error','-i',path,'-pix_fmt','gray','-f','rawvideo','-']),np.uint8).reshape(-1,270,480)
    centers=[]
    for f in frames:
        y,x=np.where(f>220)
        assert len(x)>300
        centers.append([x.mean(),y.mean()])
    return np.std(centers,axis=0).mean()
rng=np.random.default_rng(282)
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);src=p/'edit.json';parent=p/'shake.mkv'
    scene=rng.integers(20,165,(270,480),dtype='uint8')
    scene[120:150,225:255]=255
    frames=[np.roll(scene,shift,axis=(0,1)) for shift in rng.integers(-5,6,(96,2))]
    wave=rng.normal(0,.04,48000*4)
    sf.write(p/'sound.wav',wave,48000)
    sp.run(['ffmpeg','-v','error','-f','rawvideo','-pix_fmt','gray','-s','480x270','-r','24','-i','-','-i',p/'sound.wav','-c:v','ffv1','-c:a','pcm_s16le',parent],input=np.array(frames).tobytes(),check=True)
    data=dict(fps=24,size=[480,270],shots=[dict(src=parent.name,seconds=4)])
    save(src,data);old=src.read_bytes()
    nextfile=p/'smooth.json'
    report=stabilize(src,nextfile,1,6)
    before,after=jitter(parent),jitter(report['picture'])
    print('jitter px',before,after)
    assert after<before*.65 and old==src.read_bytes()
    movie=render(nextfile,False)
    assert sync(parent,movie)['status']=='pass'
    print('PASS original audio preserved and synchronized on stabilized render')
    data['shots'][0]['mute']=True
    data['audio']=[{'src':'sound.wav','envelope':[[0,.5],[4,1]]}]
    data['subs']='orig.srt'
    captions=p/'orig.srt'
    captions.write_text('1\n00:00:00,500 --> 00:00:01,400\nOne\n\n2\n00:00:01,500 --> 00:00:01,900\nRemove\n\n3\n00:00:02,500 --> 00:00:03,500\nThree\n')
    save(src,data);old=src.read_bytes()
    new=p/'short.json'
    result=ripple(src,new,1,2)
    assert result['review_cues']==[1] and result['remaining_frames']==72 and src.read_bytes()==old
    c=(p/'short.srt').read_text()
    assert 'Remove' not in c and '00:00:01,500 --> 00:00:02,500' in c and 'Remove' in captions.read_text()
    updated=json.loads(new.read_text())
    assert len(set(s['id'] for s in updated['shots']))==2 and updated['shots'][1]['in']==2
    assert updated['audio'][1]['envelope'][0]==[0,.75] and updated['audio'][1]['at']==1
    assert not preflight(new)['issues']
    movie=render(new,False)
    assert abs(duration(movie)-3)<.03
    sound=decode(movie)[:,0]
    for output,original in [(.2,.2),(1.5,2.5)]:
        a,b=round(output*48000),round(original*48000)
        assert np.corrcoef(sound[a:a+16000],wave[b:b+16000])[0,1]>.7
    print('PASS ripple duration, unique IDs, SRT retiming, cue flags, decoded audio both sides, envelope, parent intact')
