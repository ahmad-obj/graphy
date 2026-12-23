from pathlib import Path
import tempfile,subprocess,json
import numpy as np
from editor import render,ff,save
from captions_style import style,sidecar
from color_ops import compare,grade,metadata
def pixels(path,t):
    return np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-ss',str(t),'-i',path,'-frames:v','1','-pix_fmt','rgb24','-f','rawvideo','-']),np.uint8).reshape(640,360,3)
def reject(fn,*args):
    try:fn(*args)
    except ValueError:return
    raise AssertionError('Expected invalid input to fail')
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);src=p/'edit.json';srt=p/'words.srt'
    for file,hexcolor in [('gray','444444'),('light','555555')]:
        ff('-f','lavfi','-i',f'color=0x{hexcolor}:s=360x640:r=24:d=2','-c:v','libx264',p/(file+'.mp4'))
    ff('-i',p/'gray.mp4','-c:v','libx264','-x264-params','colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc',p/'hdr.mp4')
    basic=dict(size=[360,640],fps=24,shots=[dict(src='gray.mp4',seconds=1),dict(src='gray.mp4',seconds=1)])
    save(src,basic)
    proposal=compare(p/'light.mp4',.5,p/'gray.mp4',.5,'0.2,0.2,0.5,0.5')
    assert proposal['candidate']['status'].startswith('unknown')
    grade(src,p/'grade.json',1,proposal['approx_brightness'])
    graded=render(p/'grade.json',False)
    target=pixels(p/'light.mp4',.4).mean();before=pixels(graded,1.4).mean();after=pixels(graded,.4).mean()
    print('gray patch mean before, after and target',before,after,target)
    assert abs(after-target)<abs(before-target)*.4
    assert metadata(p/'hdr.mp4')['unsupported']
    save(p/'hdredit.json',dict(basic,shots=[dict(src='hdr.mp4',seconds=2)]))
    reject(grade,p/'hdredit.json',p/'wrong.json',1,0)
    reject(grade,src,p/'wrong.json',1,1)
    print('PASS reversible grade, unknown metadata, HDR guard, invalid control')
    basic['subs']='words.srt';save(src,basic)
    srt.write_text('1\n00:00:00,100 --> 00:00:00,900\nAna: Watch the right edge\n\n2\n00:00:01,100 --> 00:00:01,900\nBo: Now compare\n')
    old=srt.read_bytes()
    for mode in ('social','interview','top'):
        new=p/(mode+'.json')
        report=style(src,new,mode)
        assert report['speakers']==2 and report['reading_speed_review']
        sidecar(new,p/(mode+'.ass'))
        movie=render(new,False)
        for t in [.5,1.5]:
            frame=pixels(movie,t)
            y,x=np.where(frame.max(2)>150)
            assert len(x)>100 and x.min()>25 and x.max()<335 and y.min()>48
            assert y.max()<(226 if mode=='top' else 511)
            if mode!='top':assert y.min()>360
        print('PASS safe bounds',mode)
        if mode=='social':
            first=pixels(movie,.5);second=pixels(movie,1.5)
            assert np.max(first[:,:,0].astype(int)-first[:,:,2])>40 and np.max(second[:,:,2].astype(int)-second[:,:,0])>40
            partial=render(new,False,2,2)
            assert np.abs(pixels(partial,.5).astype(float)-second).mean()<1
    assert srt.read_bytes()==old
    for invalid in ['W'*85,r'{\pos(0,0)}bad']:
        srt.write_text('1\n00:00:00,100 --> 00:00:00,900\n'+invalid+'\n')
        reject(style,src,p/'bad.json','social')
    print('PASS speaker colors, partial render timing, SRT unchanged, overflow and markup rejection')
