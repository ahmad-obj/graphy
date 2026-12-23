"""Small adversarial fixtures. No showcase renders."""
from delivery import report,plan_checks
from editor import save,ff
from pathlib import Path
import json,tempfile
with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp);video=p/'clip.mp4';silent=p/'silent.mp4'
    ff('-f','lavfi','-i','testsrc2=size=320x240:rate=30:duration=3','-f','lavfi','-i','anoisesrc=seed=712:amplitude=.05:duration=3','-c:v','libx264','-c:a','aac',video)
    ff('-i',video,'-an','-c:v','copy',silent)
    edit=p/'edit.json'
    def base():return dict(size=[320,240],fps=30,shots=[dict(src='clip.mp4',seconds=3)])
    save(edit,base())
    clean=report(edit,video,video);print('control',clean);assert clean['technical']=='checks passed'
    for change in [dict(reveal=2.9,hold=.35),dict(title='W'*900),dict(masks=[dict(rect=[.8,0,.3,.2],range=[0,3])]),dict(focus_keys=[[0,1.2]]),dict(seconds=4),dict(src='absent.mp4')]:
        data=base();data['shots'][0].update(change);save(edit,data)
        _,_,issues=plan_checks(edit);print(next(iter(change)),issues);assert issues
    data=base();data['shots']*=2;save(edit,data);assert any('repeat' in r[-1] for r in plan_checks(edit)[-1])
    (p/'bad.srt').write_text('1\n00:00:00,000 --> 00:00:00,100\nA very long caption for this moment\n')
    data=base();data['subs']='bad.srt';data['size']=[240,320];data['audio']=[dict(src='clip.mp4')];save(edit,data)
    bad=report(edit,silent,video);reasons=[i['reason'] for i in json.load(open(bad['report']))['findings']]
    for term in ['reading speed','resolution mismatch','sound missing']:assert any(term in r for r in reasons)
    print('combined faults',reasons)
    data=base();save(edit,data)
    stereo=p/'phase.wav';ff('-f','lavfi','-i','aevalsrc=0.25*sin(440*2*PI*t)|-0.25*sin(440*2*PI*t):d=3',stereo)
    mismatch=p/'mono.mp4';ff('-i',video,'-i',stereo,'-map','0:v','-map','1:a','-c:v','copy',mismatch)
    assert any('cancels' in r['reason'] for r in report(edit,mismatch)['first'])
    print('intentional phase cancellation flagged for review')
    data=base();data['subs']='missing.srt';save(edit,data)
    bad=report(edit,video)
    assert bad['technical']=='fail' and 'missing subtitles' in bad['first'][0]['reason']
    from delivery import viewer_windows
    for cuts,repeat in [([0,1,2,3,4],True),([0,1,4,4.2,10],False),([0,.15],False)]:
        windows=viewer_windows(cuts)
        assert all(0<=r['range_s'][0]<r['range_s'][1]<=cuts[-1] and r['status']=='unverified' for r in windows)
        assert any('repetition' in r['question'] for r in windows)==repeat
    print('PASS missing captions, even cadence prompt, varied and subsecond controls')
