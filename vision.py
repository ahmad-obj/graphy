"""Local visual search. Only the pixels enter the encoder."""
import json,hashlib,os,tempfile
from pathlib import Path
import numpy as np
from PIL import Image,ImageOps
from functools import lru_cache
import onnxruntime as ort
from tokenizers import Tokenizer
from editor import cache,stamp,video_duration,analysis,ff
ROOT=Path('models/clip')
@lru_cache(maxsize=2)
def session(name):
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=3
    ort.disable_telemetry_events()
    return ort.InferenceSession(str(ROOT/f'{name}_model_quantized.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
def unit(a):
    return a/np.maximum(1e-8,np.linalg.norm(a,axis=-1,keepdims=True))
def text(query):
    tok=Tokenizer.from_file(str(ROOT/'tokenizer.json'))
    tok.enable_truncation(max_length=77)
    prompts=[query,'an image of '+query,'a video frame showing '+query]
    return unit(np.mean([unit(session('text').run(None,{'input_ids':np.array([tok.encode(q).ids],dtype=np.int64)})[0][0]) for q in prompts],axis=0))
def index(file,step=4):
    if step<=0:raise ValueError('Sample interval must be positive')
    key=[stamp(file),step,stamp(__file__),[stamp(p) for p in sorted(ROOT.iterdir())]]
    path=cache(key,'.npz')
    if not path.exists():
        cfg=json.loads((ROOT/'preprocessor_config.json').read_text())
        vec=[]; intervals=[]
        spans=json.loads(analysis('scenes',file).read_text()) or [[0,video_duration(file)]]
        with tempfile.TemporaryDirectory() as d:
            for a,b in spans:
                for i in np.arange(a,b,step):
                    j=min(i+step,b)
                    if j-i<.04:continue
                    frame=Path(d)/'frame.png'
                    ff('-ss',(i+j)/2,'-i',file,'-frames:v',1,'-vf','scale=448:-2',frame)
                    if not frame.exists():continue
                    with Image.open(frame) as src:rgb=src.convert('RGB')
                    frame.unlink()
                    views=[ImageOps.pad(rgb,(224,224),color=(122,116,104)),ImageOps.fit(rgb,(224,224))]
                    data=(np.array(views)/255-cfg['image_mean'])/cfg['image_std']
                    emb=session('vision').run(None,{'pixel_values':data.transpose(0,3,1,2).astype('float32')})[0]
                    vec.append(unit(unit(emb).mean(0)));intervals.append((i,j))
        if not vec:raise ValueError(f'No decodable samples in {file}')
        with tempfile.NamedTemporaryFile(dir=path.parent,delete=False) as tmp:
            np.savez(tmp,vec=np.array(vec),intervals=intervals)
        os.replace(tmp.name,path)
    with np.load(path) as saved:return saved['vec'],saved['intervals']
def find(query,*files,step=4):
    if not files:raise ValueError('Specify at least one video')
    q=text(query);hits=[]
    for f in files:
        v,t=index(f,step)
        for score,(a,b) in zip(v@q,t):
            hits.append(dict(file=str(f),start=round(a,3),end=round(b,3),sample=round((a+b)/2,3),cosine=round(float(score),4)))
    hits.sort(key=lambda h:-h['cosine'])
    return hits
def search(query,*files):
    hits=find(query,*files,step=float(os.getenv('GRAPHY_SAMPLE_SECONDS','4')))
    print(json.dumps(dict(status='candidates only, verify visible evidence',hits=hits[:5]),indent=2))

def desk_index():
    """Reuse the study thumbnails to avoid re-decoding the 4K originals."""
    from desk import root,cards,metrics
    rows=[]
    for key,span,tags,seen,use in cards():
        d=metrics(key)
        folder=root/key
        a,b=map(float,span.split('-'))
        for t in np.linspace(a+.1,b-.1,4):
            j=min(d['frames']-1,round((t-.1)*5))
            rows.append([key,span,j,str(folder/f'{j:05}.jpg')])
    fp=cache([stamp(__file__),stamp(ROOT/'vision_model_quantized.onnx'),stamp(ROOT/'preprocessor_config.json'),[stamp(r[3]) for r in rows]],'.npy')
    if not fp.exists():
        cfg=json.loads((ROOT/'preprocessor_config.json').read_text())
        result=[]
        for i in range(0,len(rows),6):
            pictures=[]
            for key,span,j,path in rows[i:i+6]:
                v=next(s for s in metrics(key)['streams'] if s['codec_type']=='video')
                with Image.open(path) as im:
                    w,h=im.size;ratio=v['width']/v['height']
                    crop=ImageOps.fit(im,(min(w,round(h*ratio)),min(h,round(w/ratio))))
                    pictures.extend([ImageOps.pad(crop,(224,224),color=(122,116,104)),ImageOps.fit(crop,(224,224))])
            data=(np.array(pictures)/255-cfg['image_mean'])/cfg['image_std']
            vec=session('vision').run(None,{'pixel_values':data.transpose(0,3,1,2).astype('float32')})[0]
            result.extend(unit(unit(vec).reshape(-1,2,vec.shape[1]).mean(1)))
        with tempfile.NamedTemporaryFile(dir=fp.parent,delete=False) as tmp:np.save(tmp,np.array(result))
        os.replace(tmp.name,fp)
    return rows,np.load(fp)

def browse(*terms):
    rows,mat=desk_index()
    scores=mat@text(' '.join(terms));shown=set()
    for j in np.argsort(-scores):
        key,span,frame,path=rows[j]
        if key in shown:continue
        print(f'{scores[j]:.3f}',key,span,f'{frame/5+.1:.1f}s',path)
        shown.add(key)
        if len(shown)>=4:break
