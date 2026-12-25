"""Windowed footage retrieval. Only local sampled evidence goes into the cache."""
import hashlib,json,math,os,re,sys,tempfile
from pathlib import Path
import cv2
import numpy as np
from PIL import Image,ImageOps
from editor import cache,stamp,video_duration,save,ff
from perception import OCR,flow,MODEL
from guide import terms
from vision import ROOT,session,unit,text

FACE=Path('models/face/yunet.onnx')
def identity(file):
    tag=stamp(file)
    path=cache(['content-v1',tag],'.sha256')
    if path.exists():return path.read_text()
    with Path(file).open('rb') as f:checksum=hashlib.file_digest(f,'sha256').hexdigest()
    if tag!=stamp(file):raise ValueError('Source changed during indexing')
    with tempfile.NamedTemporaryFile('w',dir=path.parent,delete=False) as tmp:tmp.write(checksum)
    os.replace(tmp.name,path)
    return checksum

def shrink(gray,bound):
    scale=min(1,bound/max(gray.shape[:2]))
    return cv2.resize(gray,None,fx=scale,fy=scale,interpolation=cv2.INTER_AREA)

def encode(frames,config):
    views=[]
    for path in frames:
        with Image.open(path) as im:
            rgb=im.convert('RGB')
            views.extend([ImageOps.pad(rgb,(224,224),color=(122,116,104)),ImageOps.fit(rgb,(224,224))])
    data=(np.array(views)/255-config['image_mean'])/config['image_std']
    result=session('vision').run(None,{'pixel_values':data.transpose(0,3,1,2).astype('float32')})[0]
    return unit(unit(result).reshape(len(frames),2,-1).mean(1))

def build(file,start,length,step):
    duration=video_duration(file)
    if not (0<=start<duration and .1<=step<=8 and step<=length<=180 and length/step<=240):
        raise ValueError('Use 0.1–8 s steps and up to 240 samples per 180 s window')
    length=min(duration-start,length)
    if length<step:raise ValueError('Choose a smaller step for the remaining window')
    source=identity(file)
    import inspect
    recipe=hashlib.sha256(''.join(inspect.getsource(fn) for fn in (build,shrink,encode)).encode()).hexdigest()
    deps=[stamp(p) if Path(p).exists() else None for p in ['engine/perception.py','engine/vision.py',FACE,MODEL,'research/ocr.sha256',*sorted(ROOT.glob('*'))]]
    out=cache(['scout',recipe,source,start,length,step,deps],'.scout')
    path=out/'samples.json'
    if path.exists():
        prior=json.loads(path.read_text())
        if all((out/r['image']).is_file() for r in prior['samples']) and (not prior['visual'] or (out/'visual.npy').is_file()):return prior,out,True
    out.mkdir(exist_ok=True)
    missing=[]
    try:reader=OCR()
    except ValueError:reader=None;missing.append('OCR unavailable')
    face=cv2.FaceDetectorYN_create(str(FACE),'',(640,360),.84,.3,100) if FACE.exists() else None
    if face is None:missing.append('face model unavailable')
    vision=(ROOT/'vision_model_quantized.onnx').exists() and (ROOT/'preprocessor_config.json').exists()
    if not vision:missing.append('image encoder unavailable')
    rows=[];prev=None
    try:
        with tempfile.TemporaryDirectory(dir=out) as folder:
            temp=Path(folder)
            ff('-threads',2,'-ss',start,'-i',file,'-t',length,'-an','-vf',f'fps=1/{step},scale=1024:1024:force_original_aspect_ratio=decrease','-threads',2,'-q:v',2,temp/'%04d.jpg')
            frames=sorted(temp.glob('*.jpg'))
            if not frames:raise ValueError('No frames in window')
            if vision:
                cfg=json.loads((ROOT/'preprocessor_config.json').read_text())
                vec=np.vstack([encode(frames[i:i+5],cfg) for i in range(0,len(frames),5)])
                np.save(temp/'visual.npy',vec)
            for i,f in enumerate(frames):
                pic=cv2.imread(str(f))
                if pic is None:raise ValueError('Frame decode failed')
                gray=cv2.cvtColor(pic,cv2.COLOR_BGR2GRAY)
                small=shrink(gray,480)
                motion=flow(prev,small);prev=small
                labels=reader.words(gray) if reader else []
                boxes=[]
                if face is not None:
                    shot=shrink(pic,640);h,w=shot.shape[:2]
                    face.setInputSize((w,h))
                    _,det=face.detect(shot)
                    for x,y,b,d in ([] if det is None else det[:,:4]):
                        boxes.append([round(float(v),4) for v in (x/w,y/h,b/w,d/h)])
                with Image.open(f) as im:
                    im.thumbnail((320,320));im.save(f,quality=87)
                rows.append(dict(at=round(start+(i+.5)*step,4),image=f.name,labels=labels,faces=boxes,motion=motion))
            if source!=identity(file):raise ValueError('Changed input')
            data=dict(sha256=source,start=start,end=start+length,step=step,duration=duration,
                      aspect=gray.shape[1]/gray.shape[0],missing=missing,visual=vision,samples=rows)
            save(temp/'samples.json',data)
            for f in frames:os.replace(f,out/f.name)
            if vision:os.replace(temp/'visual.npy',out/'visual.npy')
            os.replace(temp/'samples.json',path)
            return data,out,False
    finally:
        if reader:reader.close()

def crop_risk(boxes,aspect):
    width=min(1,(9/16)/aspect)
    return any(x<(1-width)/2 or x+w>(1+width)/2 for x,y,w,h in boxes)

def motion_run(rows,i,direction):
    return i>=2 and all(rows[j]['motion']==direction for j in (i-1,i))

def title_retry(data,out):
    """Retry unusually tall, bright lettering from existing proxies, once per index."""
    dest=out/'title-retry-v1.json'
    if dest.exists():return json.loads(dest.read_text())
    extra={}
    if 'OCR unavailable' in data['missing']:return extra
    reader=None
    try:
        for r in data['samples']:
            if r['labels']:continue
            gray=cv2.imread(str(out/r['image']),0)
            if gray is None or gray.std()<65 or np.mean(gray>190)<.2:continue
            if reader is None:reader=OCR()
            w=640;h=round(gray.shape[0]*w/gray.shape[1]*.5)
            img=cv2.resize(gray,(w,h),interpolation=cv2.INTER_AREA)
            transformed=np.pad(255-img,24,constant_values=255)
            for word in reader.words(transformed):
                if len(word['text'])<4:continue
                x,y,b,d=word['box']
                coords=[(x*(w+48)-24)/w,(y*(h+48)-24)/h,b*(w+48)/w,d*(h+48)/h]
                word['box']=[round(max(0,min(1,n)),4) for n in coords]
                word['retry']=True
                extra.setdefault(r['image'],[]).append(word)
    finally:
        if reader:reader.close()
    with tempfile.NamedTemporaryFile('w',dir=out,delete=False) as tmp:json.dump(extra,tmp)
    os.replace(tmp.name,dest)
    return extra

def candidates(query,data,out,transcript):
    bits=query.lower().split()
    directions=[k[7:] for k in bits if k.startswith('motion=')]
    if len(directions)>1 or any(k not in ('left','right','up','down','stable') for k in directions):
        raise ValueError('Specify one motion=left/right/up/down/stable')
    phrase=' '.join(k for k in bits if not k.startswith('motion='))
    q=terms(phrase)
    if not q and not directions:raise ValueError('Specify a visible detail, spoken term or motion filter')
    rows=data['samples'];step=data['step'];hits=[]
    scores=None
    if q and data['visual'] and (ROOT/'text_model_quantized.onnx').exists() and (ROOT/'tokenizer.json').exists():
        scores=np.load(out/'visual.npy')@text(phrase)
    extra=title_retry(data,out) if q and 'missing' in data and not any(terms(w['text'])&q for r in rows for w in r['labels']) else {}
    for i,r in enumerate(rows):
        if r['at']>=data['end']:continue
        if directions and not motion_run(rows,i,directions[0]):continue
        t=r['at'];a=max(data['start'],t-step/2);b=min(data['end'],t+step/2)
        labels=[w for w in r['labels']+extra.get(r['image'],[]) if terms(w['text'])&q]
        spoken=set().union(*(terms(w[2])&q for w in transcript if a<=w[0]<b))
        matched=spoken|set().union(*(terms(w['text'])&q for w in labels))
        reason=[];warnings=[]
        if labels:reason.append('screen')
        if spoken:reason.append('speech')
        if directions:reason.append('two consecutive image shifts')
        if r['faces'] and q in ({'person'},{'face'}):reason.append('face box')
        score=float(scores[i]) if scores is not None else 0
        image=scores is not None and score>=float(scores.max())-.025 and (
            score>=.30 or (score>=.28 and (scores>=.28).sum()>=2 and score>=float(np.median(scores))+.012))
        if image:reason.append('image candidate')
        if q and not (len(matched)>=math.ceil(.6*len(q)) or image or 'face box' in reason):continue
        if len(r['faces'])>1:warnings.append('multiple people, choose framing manually')
        if not r['faces'] and i and rows[i-1]['faces']:warnings.append('face detection lost or cut')
        if any(x.get('retry') for x in labels):warnings.append('rescaled OCR, verify lettering')
        if any(x['verify_number'] for x in labels):warnings.append('check digits')
        boxes=[w['box'] for w in labels]+r['faces']
        if crop_risk(boxes,data['aspect']):warnings.append('centered 9:16 crop crosses a detected box')
        if r['motion'] in ('unknown','cut or uncertain','mixed'):warnings.append('movement unresolved')
        if not matched and image:warnings.append('appearance only, inspect actual event')
        rank=len(matched)/max(1,len(q))+.2*len(reason)+score
        hits.append((rank,dict(sample_s=t,interval_s=[round(a,4),round(b,4)],handles_s=[round(max(0,a-.5),4),round(min(data['duration'],b+.5),4)],
                    thumbnail=str(out/r['image']),reason=reason,matched=sorted(matched),motion=r['motion'],face_boxes=r['faces'],label_boxes=[w['box'] for w in labels],risks=warnings,
                    cosine=round(score,4) if scores is not None else None)))
    return [x[1] for x in sorted(hits,key=lambda x:-x[0])]

def scout(query,file,start=0,length=60,step=2,words=None,*,auto=False):
    start,length,step=map(float,(start,length,step))
    parts=re.split(r'\s+then\s+',query.strip(),flags=re.I)
    if len(parts)>2:raise ValueError('Use at most two ordered details')
    from marks import matching
    if not auto and not words and len(parts)==1 and 0<=start and .1<=step<=8 and step<=length<=180 and length/step<=240:
        duration=video_duration(file)
        sha=identity(file)
        saved=matching(sha,query,start,min(start+length,duration),duration)
        if saved:
            return dict(source=str(file),sha256=sha,reused=True,status='saved marks only',hits=saved[:3],
                        limits='Manual labels. Automatic scan skipped. Use --scan for fresh retrieval.')
    transcript=json.loads(Path(words).read_text()) if words else []
    data,out,reused=build(file,start,length,step)
    hits=candidates(parts[0],data,out,transcript)
    if len(parts)==2:
        later=candidates(parts[1],data,out,transcript);pairs=[]
        for first in hits:
            second=next((r for r in later if first['sample_s']<r['sample_s']<=first['sample_s']+8),None)
            if second:pairs.append(dict(first=first,second=second,handles_s=[first['handles_s'][0],second['handles_s'][1]]))
        hits=pairs
    return dict(source=str(file),sha256=data['sha256'],index=str(out/'samples.json'),reused=reused,
                status='review candidates' if hits else 'no supported match',missing=data['missing'],
                limits='Samples can miss events. Sequence shows order only. Motion is image displacement. No identity, camera or action claim.',hits=hits[:3])
if __name__=='__main__':
    auto=sys.argv[1:2]==['--scan']
    if auto:sys.argv.pop(1)
    if not 3<=len(sys.argv)<=7:sys.exit('Usage: ./studio scout QUERY FILE [START LENGTH STEP WORDS.json]')
    try:print(json.dumps(scout(*sys.argv[1:],auto=auto),indent=2))
    except (ValueError,OSError) as exc:sys.exit(str(exc))
