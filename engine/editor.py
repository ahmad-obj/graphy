"""./studio COMMAND [arguments]   •   paths relative to Graphy
manifest EDIT NEW.json | relink EDIT NEW MANIFEST SEARCH_DIR
portrait EDIT NEW [SAMPLE_STEP]
bake TRACKS.json NEW.json  (frame samples for motion)
delivery EDIT MASTER [REFERENCE [expected_ms]]
sounds "QUERY" | audition "QUERY" | pauses STEM [START-END ...] | drift REF CANDIDATE [expected_ms] | dialogue FILE NEW.wav [light|noise|clicks]
scan FILE [STEP START LENGTH] | select "QUERY" FILE [START LENGTH STEP WORDS.json]
variant EDIT NEW ASPECT | swap EDIT NEW SHOT FILE [IN] | retime EDIT NEW SHOT CURVE.json | cover EDIT NEW SHOT BOXES.json
brief GENRE AND INTENT... | cards TECHNIQUE OR STUDY ID... | explore VISUAL QUERY...
timing ID START END
look VISUAL TERMS... | study TERMS... | strip ID START [LENGTH COUNT] | desk
visual "QUERY" FILE... | preflight EDIT | audit FILE [REFERENCE [expected_ms]]
sync REFERENCE CANDIDATE [expected_ms [at [seconds]]] | prepare FILE...
insert EDIT NEW CLIP AT SECONDS [TRIM] | multicam EDIT NEW ANGLE AT SECONDS
reframe EDIT NEW SHOT_NUMBER TRACK.json | otio EDIT OUT.otio
similar [WORDS.json] QUERY...
captions WORDS.json OUT.srt [maxWords] | cue knock/air/rise/bed OUT.wav [seconds] | recipe ID
doctor | inspect FILE | proxy FILE | sheet FILE | scenes FILE | beats FILE
track FILE x y width height | words FILE [model] | voice TEXTFILE OUTPUT.wav [voice]
refs TERMS... | index FILE TITLE TAGS RIGHTS | search TRANSCRIPT.json QUERY
new DIR FILE... | preview EDIT.json [first last] | export EDIT.json [first last]
review FILE | film OUTPUT.mp4 [--props=FILE.json] | remotion ... | hyperframes ...
"""
import os,sys,json,subprocess as sp,hashlib,shutil,re,tempfile,math
from pathlib import Path as P
def run(*args):
    return sp.check_output(list(map(str,args)),text=True).strip()
def ff(*args):
    return run('ffmpeg','-loglevel','error','-nostdin','-n',*args)
from functools import lru_cache
def info(f):
    return probe(*stamp(f))

@lru_cache(maxsize=512)
def probe(f,size,mtime,ctime):
    return json.loads(run('ffprobe','-v','error','-show_entries','format=duration:stream=codec_type,codec_name,width,height,avg_frame_rate,duration,sample_rate','-of','json',f))
def duration(f):return float(info(f)['format']['duration'])
def video_duration(f):
    video=next((s for s in info(f)['streams'] if s['codec_type']=='video'),None)
    if not video:raise ValueError(f'No video stream in {f}')
    return float(video.get('duration',duration(f)))
def audio(f):return any(s['codec_type']=='audio' for s in info(f)['streams'])
def stamp(f):
    p=P(f).resolve()
    return [str(p),p.stat().st_size,p.stat().st_mtime_ns,p.stat().st_ctime_ns]
def cache(k,suffix):
    d=P('.cache/media');d.mkdir(parents=True,exist_ok=True)
    return d/(hashlib.sha256(json.dumps([stamp(__file__),k]).encode()).hexdigest()[:24]+suffix)
def save(p,data):
    p.write_text(json.dumps(data,indent=2,ensure_ascii=False))
def analysis(cmd,f,*args):
    p=cache([stamp(f),cmd,args],{'proxy':'.mp4','sheet':'.jpg'}.get(cmd,'.json'))
    if p.exists():return p
    with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
        component=P(tmp)/p.name
        if cmd=='proxy':
            ff('-i',f,'-vf',"scale='min(720,iw)':-2",'-c:v','libx264','-preset','veryfast','-crf',26,'-c:a','aac',component)
        elif cmd=='sheet':
            ff('-i',f,'-vf',f"fps=12/{video_duration(f)},scale=240:-2,tile=4x3:padding=2",'-frames:v',1,component)
        elif cmd=='words':
            model_arg=args[0] if args else 'models/whisper-tiny.en'
            if not args and not P('models/whisper-tiny.en/model.bin').is_file():
                raise ValueError("Whisper model not installed. Run './setup --with-ai' or pass a local faster-whisper directory.")
            from faster_whisper import WhisperModel
            model=WhisperModel(model_arg,device='cpu',compute_type='int8',cpu_threads=4)
            import numpy as np
            signal=sp.check_output(['ffmpeg','-v','error','-i',str(f),'-ac','1','-ar','16000','-f','f32le','-'])
            segments,_=model.transcribe(np.frombuffer(signal,dtype='float32'),word_timestamps=True)
            save(component,[[round(w.start,3),round(w.end,3),w.word] for s in segments for w in s.words])
        elif cmd=='beats':
            import librosa
            y,sr=librosa.load(str(f))
            _,beats=librosa.beat.beat_track(y=y,sr=sr,units='time')
            save(component,beats.round(3).tolist())
        elif cmd=='scenes':
            from scenedetect import detect,ContentDetector
            save(component,[[a.seconds,b.seconds] for a,b in detect(str(f),ContentDetector(),start_in_scene=True)])
        elif cmd=='track':
            import cv2
            cap=cv2.VideoCapture(str(f));x,y,w,h=map(int,args)
            ok,img=cap.read();template=img[y:y+h,x:x+w].copy();rows=[]
            while ok:
                left=max(0,x-60);top=max(0,y-60)
                score=cv2.matchTemplate(img[top:y+h+60,left:x+w+60],template,cv2.TM_CCOEFF_NORMED)
                _,v,_,(i,j)=cv2.minMaxLoc(score)
                if v>.6:x,y=left+i,top+j
                rows.append([len(rows),x,y,round(v,3)])
                ok,img=cap.read()
            cap.release();save(component,rows)
        component.rename(p)
    return p

def default_font():
    name=os.environ.get('GRAPHY_FONT','DejaVu Sans')
    path=run('fc-match','-f','%{file}',name)
    if not path or not P(path).is_file():
        raise ValueError(f'Font not found ({name}). Install DejaVu Sans or set GRAPHY_FONT.')
    return path

def fit_title(text,width,height):
    from PIL import ImageFont
    font=default_font()
    for size in range(int(min(width,height)*.063),max(9,int(min(width,height)*.045))-1,-1):
        face=ImageFont.truetype(font,size)
        lines=[]
        for paragraph in text.splitlines():
            line=''
            for word in paragraph.split():
                candidate=(line+' '+word).strip()
                if line and face.getlength(candidate)>width*.81:
                    lines.append(line)
                    line=word
                else:line=candidate
            if line:lines.append(line)
        if lines and len(lines)<=3 and all(face.getlength(v)<=width*.81 for v in lines):
            return font,size,'\n'.join(lines)
    raise ValueError('Title does not fit three lines. Shorten it or use a dedicated composition.')

def render(edit,draft,first='1',last=None):
    from mix import lane,expression
    path=P(edit).resolve();root=path.parent;data=json.loads(path.read_text())
    width,height=data['size'];fps=data.get('fps',30)
    if draft:width,height=[2*round(x*540/max(width,height)/2) for x in (width,height)]
    if not 1<=int(first)<=int(last or len(data['shots']))<=len(data['shots']):
        raise ValueError('Range must be inside the timeline, starting at shot 1 or later')
    shots=data['shots'][int(first)-1:int(last) if last else None]
    assert shots and width%2==height%2==0 and 0<fps<=120
    base=('draft' if draft else 'master')+f'-{first}-{last or "end"}'
    out=root/(base+'.mp4');i=1
    while out.exists() or out.with_suffix('.json').exists():i+=1;out=root/f'{base}-v{i}.mp4'
    # Reuse only verified draft inputs. Always give the editor a separate version.
    engine=[stamp('engine/mix.py'),stamp(shutil.which('ffmpeg'))]
    if any(s.get('title') for s in shots):engine.append(stamp(default_font()))
    if any(isinstance(s.get('grade'),dict) for s in shots):engine.append(stamp('engine/color_ops.py'))
    assets=[root/layer['src'] for shot in shots for layer in shot.get('layers',[])]
    if assets:engine.append(stamp('engine/composite.py'))
    # A region depends on its timeline origin, even when the selected pictures match.
    offset=sum(round(s['seconds']*fps) for s in data['shots'][:int(first)-1])/fps
    total=sum(round(s['seconds']*fps) for s in shots)/fps
    lanes=[l for l in data.get('audio',[]) if l.get('at',0)-offset<total
           and ('seconds' not in l or l.get('at',0)-offset+l['seconds']>0)]
    reuse=draft and not data.get('subs') and not os.environ.get('GRAPHY_NO_REUSE')
    if reuse:
        dependencies=[stamp(root/s['src']) for s in [*shots,*lanes]]+[stamp(f) for f in assets]
        region=[offset,fps,width,height,shots,lanes]
        marker=cache(['preview-region',str(root),region,engine,dependencies],'.draft.json')
        if marker.exists():
            try:
                prior=json.loads(marker.read_text())
                prev=P(prior[0])
                if prev.parent==root and prev.name.startswith('draft-') and prev.suffix=='.mp4' and not prev.is_symlink() and stamp(prev)==prior:
                    shutil.copyfile(prev,out)
                    if stamp(prev)==prior:
                        save(out.with_suffix('.json'),data)
                        return out
                    out.unlink()
            except (OSError,ValueError,IndexError,TypeError):
                if out.exists():raise
    parts=[]
    for s in shots:
        f=root/s['src'];start=s.get('in',0);speed=s.get('speed',1)
        frames=round(s['seconds']*fps);t=frames/fps
        image=f.suffix.lower() in ('.jpg','.png','.webp','.jpeg')
        if frames<=0 or start<0 or not .5<=speed<=2:
            raise ValueError(f'Invalid timing for {f}')
        if not image and start+t*speed>video_duration(f)+.05:
            raise ValueError(f'Cut ends beyond the video stream of {f}')
        p=cache([s,stamp(f),fps,frames,engine,[stamp(root/l['src']) for l in s.get('layers',[])],'float-before-tempo-v1',width,height,fps],'.mkv');parts.append(p.resolve())
        if p.exists():continue
        x=s.get('focus',.5);assert 0<=x<=1
        if 'focus_keys' in s:
            if any(not 0<=float(v)<=1 for _,v in s['focus_keys']):raise ValueError('Crop outside frame')
            x=expression(s['focus_keys'])
        vf=[f"setpts=(PTS-STARTPTS)/{speed}",f'fps={fps}',f'scale={width}:{height}:force_original_aspect_ratio=increase',f"crop={width}:{height}:'(iw-ow)*({x})':(ih-oh)/2",'setsar=1','format=yuv420p','tpad=stop_mode=clone:stop_duration=0.1']
        if 'time_map' in s:
            from changes import validate_curve
            validate_curve(s['time_map'],s['seconds'])
            if speed!=1 or image or (not s.get('mute') and audio(f)):raise ValueError('Retiming requires muted video at normal initial speed')
            mapping=expression(s['time_map'],'((PTS-STARTPTS)*TB)')
            vf[0]=f"trim=duration={t},settb=AVTB,setpts='{mapping}/TB'"
        if s.get('mirror'):vf.append('hflip')
        if s.get('grade'):
            from color_ops import filters as grade_filter,metadata
            if isinstance(s['grade'],dict) and metadata(f)['unsupported']:raise ValueError('Normalize HDR or wide gamut before grading')
            vf.append(grade_filter(s['grade']))
        if 'blur' in s:
            scale=width/data['size'][0]
            vf.append('delogo='+':'.join(str(max(1,round(n*scale))) for n in s['blur']))
        for mask in s.get('masks',[]):
            a,b=map(float,mask['range']);xx,yy,ww,hh=map(float,mask['rect'])
            if not (0<=a<b and 0<=xx<xx+ww<=1 and 0<=yy<yy+hh<=1):raise ValueError('Invalid mask coordinates')
            vf.append(f"drawbox=x=iw*{xx}:y=ih*{yy}:w=iw*{ww}:h=ih*{hh}:color=black:t=fill:enable='between(t,{a},{b})'")
        if 'fade' in s:vf.append(f"fade=in:d={s['fade']}")
        sound=not image and audio(f) and not s.get('mute')
        with tempfile.TemporaryDirectory(dir=p.parent) as tmp:
            component=P(tmp)/p.name
            if s.get('title'):
                font,size,wrapped=fit_title(s['title'],width,height)
                title=P(tmp)/'title';title.write_text(wrapped)
                vf.append(f"drawtext=textfile={title}:expansion=none:fontcolor=white:fontfile={font}:fontsize={size}:line_spacing=4:box=1:boxcolor=black@0.65:boxborderw=6:x=(w-tw)/2:y=h*.77-th")
            extra=[];picture=['-map','0:v:0','-vf',','.join(vf)]
            if s.get('layers'):
                if s.get('masks') or s.get('blur'):raise ValueError('Flatten masks before layering')
                from composite import graph
                extra,picture=graph(root,s['layers'],vf,1 if sound else 2,width,fps,t)
            ff(*(['-loop',1] if image else ['-ss',start]),'-i',f,*([] if sound else ['-f','lavfi','-i','anullsrc=r=48000:cl=stereo']),*extra,*picture,'-map','0:a:0' if sound else '1:a','-af',f"asetpts=PTS-STARTPTS,aformat=sample_fmts=fltp,atempo={speed},volume={s.get('gain',1)},aresample=48000,apad,afade=t=out:st={max(0,t-.008)}:d=0.008",'-ac',2,'-t',t,'-c:v','libx264','-preset','veryfast','-crf',25 if draft else 14,'-c:a','pcm_s16le',component)
            component.rename(p)
    with tempfile.TemporaryDirectory() as tmp:
        playlist=P(tmp)/'cuts';playlist.write_text(''.join(f"file '{p}'\n" for p in parts))
        inputs=['-f','concat','-safe',0,'-i',playlist];filters=[];labels='[0:a]'
        for layer in lanes:
            at=layer.get('at',0)-offset
            if at>=total:continue
            src=root/layer['src'];seek=layer.get('in',0)+max(0,-at)
            if seek>=duration(src):continue
            i=len(filters)+1
            track=lane(layer,i,at,duration(src)-layer.get('in',0))
            if track is None:continue
            inputs+=['-ss',seek,'-i',src]
            filters.append(track)
            labels+=f'[a{i}]'
        filters.append(labels+f'amix=inputs={len(filters)+1}:duration=first:normalize=0,alimiter=limit=0.88:level=false:latency=true[mix]')
        video=['-c:v','copy']
        if data.get('subs'):
            if data.get('caption_style'):
                from captions_style import compile_track
                sub=P(tmp)/'subs.ass'
                sub.write_text(compile_track(root,data)[0],encoding='utf-8')
            else:
                sub=P(tmp)/'subs.srt';shutil.copy(root/data['subs'],sub)
            video=['-vf',f'setpts=PTS+{offset}/TB,subtitles={sub},setpts=PTS-STARTPTS','-c:v','libx264','-crf',17]
        ff(*inputs,'-filter_complex',';'.join(filters),'-map','0:v','-map','[mix]',*video,'-c:a','aac','-b:a','192k','-t',total,'-movflags','+faststart',out)
        save(out.with_suffix('.json'),data)
        if reuse and dependencies==[stamp(root/s['src']) for s in [*shots,*lanes]]+[stamp(f) for f in assets]:
            pending=marker.with_suffix(f'.{os.getpid()}.tmp')
            save(pending,stamp(out));pending.replace(marker)
        return out

def review(f,quiet=False):
    data=info(f);streams=data['streams'];flags=[]
    vid=next(s for s in streams if s['codec_type']=='video')
    if not audio(f):flags.append('silent track absent')
    if any(abs(float(s.get('duration',duration(f)))-duration(f))>.12 for s in streams):flags.append('check duration drift')
    result=sp.run(['ffmpeg','-xerror','-i',f,'-vf','blackdetect=d=0.15,freezedetect=d=1','-af','silencedetect=n=-50dB:d=1,ebur128=peak=true:framelog=verbose','-f','null','-'],stderr=sp.PIPE,text=True,check=True)
    for line in result.stderr.splitlines():
        if re.search(r'black_start|freeze_|silence_|LUFS|Peak:',line):flags.append(line.split(']')[-1].strip())
    peak=next((float(l.split()[1]) for l in flags if 'Peak:' in l),None)
    if peak is not None and peak> -1:flags.append('inspect true peak above -1 dB')
    report=cache([stamp(f),'review'],'.json')
    save(report,dict(media=data,observations=flags,sheet=str(analysis('sheet',f))))
    if not quiet:print(report,flags[:8],analysis('sheet',f))
    return json.loads(report.read_text())

def refs(q):
    terms=re.findall(r'\w+',q.lower())
    hits=[]
    for file in P('library').glob('*.tsv'):
        for line in file.read_text().splitlines():
            words=re.findall(r'\w+',line.lower().replace('-',' '))
            score=sum(w in words for w in terms)
            if score:hits.append((score,line))
    for score,line in sorted(hits,reverse=True)[:8]:print(line[:320])

def main(cmd='',*args):
    if cmd=='portrait':
        from framing import portrait
        return portrait(*args)
    if cmd=='delivery':
        from delivery import report
        result=report(*args)
        print(json.dumps(result))
        if result['technical']=='fail':sys.exit(1)
        return
    if cmd in ('swap','retime','variant','cover','manifest','relink'):
        import changes
        return getattr(changes,cmd)(*args)
    if cmd in ('sounds','audition','pauses','drift','dialogue'):
        import sounddesk
        print(json.dumps(getattr(sounddesk,cmd)(*args),default=str));return
    if cmd in ('scan','select'):
        import perception
        print(json.dumps(getattr(perception,cmd)(*args),default=str,ensure_ascii=False));return
    if cmd in ('brief','cards','explore'):
        import guide
        print(json.dumps(getattr(guide,cmd)(' '.join(args)),ensure_ascii=False,indent=2));return
    if cmd=='note':
        from desk import note
        return print(note(*args))
    if cmd=='timing':
        from desk import timing
        return print(json.dumps(timing(*args)))
    if cmd in ['study','strip','desk']:
        import desk
        if cmd=='study':return desk.lookup(*args)
        if cmd=='strip':return print(desk.strip(*args))
        desk.build()
        return print(desk.root/'index.html')
    if cmd=="look":
        from vision import browse
        return browse(*args)
    if cmd=='visual':
        from vision import search
        return search(*args)
    if cmd in ('audit','sync','preflight'):
        import checks
        result=getattr(checks,cmd)(*args)
        if result is not None:print(json.dumps(result,indent=2))
        if cmd=='preflight' and result['issues']:sys.exit(1)
        return
    if cmd in ('insert','multicam','otio','reframe'):
        import timeline
        return getattr(timeline,{'otio':'interchange'}.get(cmd,cmd))(*args)
    if cmd=='prepare':
        for f in args:
            print(json.dumps(dict(file=f,seconds=video_duration(f),audio=audio(f),sheet=str(analysis('sheet',f)),scenes=str(analysis('scenes',f)))))
        return
    if cmd in ("captions","cue","recipe","similar"):
        import enrich
        return getattr(enrich,cmd)(*args)
    if cmd=='doctor':
        for dep in ['ffmpeg','ffprobe','chromium','node','remotion','hyperframes']:print(dep,shutil.which(dep))
        import cv2,librosa,faster_whisper,kokoro_onnx,scenedetect
        print('Available GiB',round(shutil.disk_usage('.').free/2**30,2))
    elif cmd=='inspect':print(info(*args))
    elif cmd in ['proxy','sheet','beats','track','words','scenes']:print(analysis(cmd,*args))
    elif cmd=='voice':
        model_path,voices_path=P('models/models/kokoro-v1.0.onnx'),P('models/voices/voices-v1.0.bin')
        if not model_path.is_file() or not voices_path.is_file():
            raise ValueError("Kokoro TTS models not installed. Run './setup --with-ai'.")
        from kokoro_onnx import Kokoro
        import soundfile as sf
        text,out,*rest=args
        assert not P(out).exists()
        a,sr=Kokoro(str(model_path),str(voices_path)).create(P(text).read_text(),voice=rest[0] if rest else 'af_heart',speed=1,lang='en-us')
        sf.write(out,a,sr)
    elif cmd=='init':
        dest=args[0]
        root=P(dest).resolve()
        root.mkdir(parents=True,exist_ok=True)
        edit_file=root/'edit.json'
        if not edit_file.exists():
            save(edit_file,dict(version=2,size=[1080,1920],fps=30,shots=[],audio=[]))
        brief_file=root/'brief.md'
        if not brief_file.exists():
            brief_file.write_text('# Project Brief\n\n- **Audience & goal:** \n- **Aspect & duration:** 9:16 (1080x1920), 30 fps\n- **Key message / payoff:** \n- **Constraints:** \n')
        review_file=root/'review.md'
        if not review_file.exists():
            review_file.write_text('# Review Log\n\nRun `./studio preflight edit.json` and `./studio delivery edit.json MASTER.mp4` before final sign-off.\n')
        print(str(root))
    elif cmd=='refs':refs(' '.join(args))
    elif cmd=='index':
        f,title,tags,rights=args
        with open('library/local.tsv','a') as stream:print(title,tags,rights,f,analysis('sheet',f),analysis('scenes',f),sep='\t',file=stream)
    elif cmd=='search':
        words=json.loads(P(args[0]).read_text())
        print([words[max(0,i-4):i+6] for i,w in enumerate(words) if args[1].lower() in w[2].lower()][:5])
    elif cmd=='new':
        dest,*files=args;root=P(dest)
        if not files:raise ValueError('Use new DIR VIDEO...')
        shots=[dict(id=f'clip-{i}',src=os.path.relpath(f,root),seconds=math.floor(video_duration(f)*30)/30) for i,f in enumerate(files,1)]
        if any(s['seconds']<=0 for s in shots):raise ValueError('Clip shorter than one frame')
        root.mkdir(parents=True)
        main('init',str(root))
        save(root/'edit.json',dict(version=2,size=[1920,1080],fps=30,shots=shots,audio=[]))
    elif cmd in ('preview','export'):print(render(args[0],cmd=='preview',*args[1:]))
    elif cmd=='review':review(*args)
    else:sys.exit(f"Unknown command {cmd!r}. Run ./studio help")
if __name__=='__main__':
    try:main(*sys.argv[1:])
    except (ValueError,OSError,IndexError,TypeError,KeyError) as err:
        sys.exit(f'{err}. Check command arguments in WORKFLOWS.md')
