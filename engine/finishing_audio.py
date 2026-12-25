"""Private stem operations and editable dialogue-driven automation."""
from pathlib import Path
import math,json,re,subprocess as sp,tempfile
import numpy as np
from scipy.signal import find_peaks
from editor import ff,duration,stamp,cache,save
from timeline import derive,write

def decode(file,rate=48000,channels=2,at=0,length=None):
    args=['ffmpeg','-v','error','-ss',str(at),'-i',str(file)]
    if length is not None:args+=['-t',str(length)]
    raw=sp.check_output(args+['-map','0:a:0','-ar',str(rate),'-ac',str(channels),'-f','f32le','-'])
    return np.frombuffer(raw,np.float32).reshape(-1,channels)

def levels(y,n):
    count=len(y)//n
    if not count:raise ValueError('Stem too short')
    return 10*np.log10(np.mean(y[:count*n].reshape(count,-1)**2,axis=1)+1e-12)

def duck(edit,new,voice,bed,db=9):
    root,d=derive(edit,new);db=float(db);lanes=d.get('audio',[])
    numbers=[int(voice),int(bed)]
    if not all(1<=i<=len(lanes) for i in numbers) or voice==bed or int(voice)==int(bed) or not 1<=db<=24:
        raise ValueError('Choose distinct one-based voice and bed layers and 1–24 dB')
    lead,music=[lanes[k-1] for k in numbers]
    if music.get('envelope'):raise ValueError('Preserve the existing automation. Start with a clean bed layer.')
    if lead.get('envelope') or lead.get('gain',1)<=0:raise ValueError('Print the automated or muted narration before detection')
    def span(l):
        available=duration(root/l['src'])-l.get('in',0)
        return min(available,l.get('seconds',available))
    vlen=span(lead);mlen=span(music)
    if not 0<vlen<=1800 or mlen<=0:raise ValueError('Use a valid dialogue chapter up to 30 minutes')
    level=levels(decode(root/lead['src'],16000,2,lead.get('in',0),vlen),320)
    threshold=max(-48,float(np.percentile(level,95))-22)
    speech=np.flatnonzero(level>threshold)
    groups=[]
    for run in np.split(speech,np.flatnonzero(np.diff(speech)>23)+1):
        if len(run)<3:continue
        shift=lead.get('at',0)-music.get('at',0)
        a=shift+int(run[0])*.02;b=shift+(int(run[-1])+1)*.02
        if b<=0 or a>=mlen:continue
        groups.append([a,b])
    if not groups:raise ValueError('No audible dialogue overlapping the selected bed')
    gain=10**(-db/20);env=[]
    for a,b in groups:env.extend([[a-.08,1],[a,gain],[b+.09,gain],[b+.35,1]])
    if len(env)>72:raise ValueError('Split into shorter dialogue chapters for editable automation')
    t,v=zip(*env)
    keys=sorted({0.,round(mlen,6),*(round(x,6) for x in t if 0<x<mlen)})
    music['envelope']=[[x,round(float(np.interp(x,t,v)),6)] for x in keys]
    write(new,d)
    return dict(detected_regions=len(groups),threshold_dbfs=round(threshold,2),reduction_db=db,
                review='Energy-driven only. Inspect breaths, background noise and the first syllable.')

def repair(file,out,start,end,room,fade_ms=12):
    start,end,room,fade_ms=map(float,(start,end,room,fade_ms))
    length=duration(file)
    if not (0<=start<end<=length<=600 and 0<=room<=length-(end-start) and 1<=fade_ms<=100):
        raise ValueError('Use valid windows on a stem up to ten minutes, fade 1–100 ms')
    if Path(out).suffix.lower()!='.wav':raise ValueError('Supply a new WAV filename')
    if max(start,room)<min(end,room+end-start):raise ValueError('Select clean room tone outside the repair')
    rate=48000
    a,b,r=[round(x*rate) for x in (start,end,room)]
    n=b-a;fade=min(round(rate*fade_ms/1000),n//2)
    if fade<2:raise ValueError('Repair must span at least four samples')
    y=decode(file).copy()
    if max(b,r+n)>len(y):raise ValueError('Not enough audio to supply this repair')
    original=y[a:b].copy()
    patch=y[r:r+n].copy()
    ref=np.concatenate([y[max(0,a-4800):a],y[b:b+4800]])
    if not len(ref):raise ValueError('Need handles for level matching')
    rms=lambda v:float(np.sqrt(np.mean(v**2)))
    match=float(np.clip(rms(ref)/max(rms(patch),1e-7),.5,2))
    weights=np.ones(n)
    weights[:fade]=np.sin(np.linspace(0,np.pi/2,fade))**2
    weights[-fade:]=weights[:fade][::-1]
    y[a:b]=original*(1-weights[:,None])+patch*match*weights[:,None]
    if np.max(np.abs(y[a:b]))>=1:raise ValueError('Patch would clip')
    sp.run(['ffmpeg','-v','error','-n','-f','f32le','-ar',str(rate),'-ac','2','-i','-','-c:a','pcm_s24le',str(out)],input=y.tobytes(),check=True)
    return dict(repaired_s=[start,end],tone_source_s=room,match_gain=round(match,4),fade_samples=fade,review='Check that no speech or breath was removed')

def measure(file):
    r=sp.run(['ffmpeg','-nostdin','-hide_banner','-i',str(file),'-map','0:a:0','-af','aformat=channel_layouts=stereo,loudnorm=print_format=json','-f','null','-'],stderr=sp.PIPE,text=True,check=True)
    report=json.loads(r.stderr[r.stderr.rindex('{'):r.stderr.rindex('}')+1])
    level,peak=float(report['input_i']),float(report['input_tp'])
    if not all(math.isfinite(v) for v in (level,peak)):raise ValueError('Loudness undefined. Check silent or very short source.')
    return level,peak

def matchlevel(dry,wet,directory):
    out=Path(directory)
    if out.exists():raise FileExistsError(out)
    if abs(duration(dry)-duration(wet))>.025:raise ValueError('Match lengths before comparing treatments')
    before=[measure(f) for f in (dry,wet)]
    target=min(-18.,*(level-peak-1.5 for level,peak in before))
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp);stats=[]
        for i,f in enumerate((dry,wet)):
            dest=root/('dry.wav' if i==0 else 'treated.wav')
            ff('-i',f,'-map','0:a:0','-af',f'aresample=48000:async=1:first_pts=0,aformat=channel_layouts=stereo,volume={target-before[i][0]}dB,apad=whole_len={round(duration(dry)*48000)},atrim=end_sample={round(duration(dry)*48000)}','-ar',48000,'-c:a','pcm_s24le',dest)
            stats.append(measure(dest))
        delta=abs(stats[0][0]-stats[1][0])
        if delta>.3 or max(x[1] for x in stats)>-1:raise ValueError('Recheck loudness or peak after gain matching')
        report=dict(target_lufs=round(target,2),before_lufs_dbtp=before,after_lufs_dbtp=stats,delta_lu=round(delta,2),listening='unverified')
        save(root/'levels.json',report)
        root.rename(out)
    return report

def accents(file,start=0,length=60):
    start,length=float(start),float(length)
    if not 0<=start<duration(file) or not .5<=length<=600:raise ValueError('Use a valid 0.5–600 second window')
    out=cache([stamp(file),stamp(__file__),start,length],'.accents.json')
    if not out.exists():
        db=levels(decode(file,16000,2,start,length),160)
        change=np.maximum(0,np.diff(db,prepend=db[0]))
        peaks,_=find_peaks(change,distance=12,prominence=4)
        hits=[round(start+i*.01,3) for i in peaks if db[i]>-48]
        smoothed=np.convolve(np.maximum(db,-70),np.ones(40)/40,mode='valid')
        valleys,_=find_peaks(-smoothed,distance=110,prominence=8)
        data=dict(accents_s=hits,possible_breaks_s=[round(start+i*.01+.2,3) for i in valleys],review='Energy only. Confirm phrase, pickup and perceptual sync by ear.')
        save(out,data)
    data=json.loads(out.read_text())
    return dict(index=str(out),first_accents=data['accents_s'][:10],first_breaks=data['possible_breaks_s'][:6],review=data['review'])

def soften(file,out,regions):
    """Treat only manually selected events. Preserve timing and untreated samples."""
    from scipy.signal import butter,sosfiltfilt
    if not 0<duration(file)<=600 or Path(out).suffix.lower()!='.wav':
        raise ValueError('Use a stem up to ten minutes and a new WAV output')
    rate=48000
    signal=decode(file).copy()
    before=0
    events=json.loads(Path(regions).read_text())
    if not isinstance(events,list) or not events:raise ValueError('Supply a nonempty event list')
    for start,end,kind,value in events:
        if not all(type(v) in (float,int) and math.isfinite(v) for v in [start,end,value]):
            raise ValueError('Expected numeric seconds and treatment value')
        a,b=round(start*rate),round(end*rate)
        if not before<=a<b<=len(signal) or not .02<=end-start<=3:
            raise ValueError('Use ordered, separate 20 ms to 3 second events inside the stem')
        before=b
        raw=signal[a:b]
        if kind=='breath' and 0<value<=12:
            wet=raw*10**(-value/20)
        elif kind=='plosive' and 50<=value<=180:
            # Context pads the zero-phase filter. Only the marked range is blended.
            first=max(a-4800,0)
            sos=butter(2,value,'highpass',fs=rate,output='sos')
            wet=sosfiltfilt(sos,signal[first:b+4800],axis=0)[a-first:b-first]
        else:raise ValueError('Choose breath reduction (0–12 dB) or plosive high-pass (50–180 Hz)')
        fade=min(720,(b-a)//3)
        env=np.ones((b-a,1))
        env[:fade,0]=np.sin(np.linspace(0,np.pi/2,fade))**2
        env[-fade:]=env[:fade][::-1].copy()
        signal[a:b]=raw+env*(wet-raw)
    if not np.isfinite(signal).all() or abs(signal).max()>=1:raise ValueError('Check source or treatment peaks')
    sp.run(['ffmpeg','-v','error','-n','-f','f32le','-ar',str(rate),'-ac','2','-i','-','-c:a','pcm_s24le',str(out)],input=signal.tobytes(),check=True)
    return dict(events=len(events),samples=len(signal),review='Compare matched playback for consonant loss, thinned vowels and abrupt ambience')

def spot(edit,new,sheet):
    """Place independent effects by audible contact, allowing intentional pre-roll."""
    root,d=derive(edit,new)
    fps=d.get('fps',30)
    total=sum(round(s['seconds']*fps) for s in d['shots'])/fps
    cues=json.loads(Path(sheet).read_text())
    if not isinstance(cues,list) or not cues:raise ValueError('Provide cue rows')
    for cue in cues:
        if set(cue)-{'src','frame','contact','offset_ms','db','seconds','fade_out','label'}:
            raise ValueError('Unknown spot parameter')
        frame=cue['frame']
        contact=cue['contact']
        offset=cue.get('offset_ms',0)
        db=cue.get('db',-9)
        if type(frame)!=int or not 0<=frame<round(total*fps) or not -60<=db<=0 or not -1000<=offset<=1000:
            raise ValueError('Check contact frame, gain or signed offset')
        file=root/cue['src']
        from editor import audio
        if not file.is_file() or not audio(file):raise ValueError('Expected a local audio source')
        length=cue.get('seconds',duration(file))
        start=frame/fps+offset/1000-contact
        fade=cue.get('fade_out',0)
        if not (0<=contact<length<=duration(file)+1e-6 and 0<=start<=total-length+1e-6 and 0<=fade<=length-contact):
            raise ValueError('Check cue head, tail, contact and fade. Add handles or trim explicitly.')
        lane=dict(src=cue['src'],at=start,gain=10**(db/20),seconds=length,fade_out=fade)
        if 'label' in cue:lane['label']=cue['label']
        d.setdefault('audio',[]).append(lane)
    write(new,d)
