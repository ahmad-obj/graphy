import json,re,math
from pathlib import Path
def captions(src,out,count='5'):
    def tc(t):
        t=round(t*1000)
        return f'{t//3600000:02}:{t//60000%60:02}:{t//1000%60:02},{t%1000:03}'
    lines=[];phrase=[]
    for row in json.loads(Path(src).read_text())+[None]:
        if phrase and (not row or len(phrase)>=int(count) or row[0]-phrase[-1][1]>.4 or re.search(r'[.!?,]$',phrase[-1][2]) or sum(len(w[2]) for w in phrase)+len(row[2])>34):
            lines.append(f"{len(lines)+1}\n{tc(phrase[0][0])} --> {tc(phrase[-1][1])}\n"+' '.join(x[2].strip() for x in phrase)+'\n')
            phrase=[]
        if row:phrase.append(row)
    with open(out,'x') as f:f.write('\n'.join(lines))
def cue(name,out,seconds='1'):
    import numpy as np,soundfile as sf
    t=np.arange(round(float(seconds)*48000))/48000;u=t/float(seconds)
    rng=np.random.default_rng(11)
    if name=='knock':a=np.exp(-15*u)*np.sin(2*np.pi*(63*t-2*np.exp(-45*t)))
    elif name=='rise':a=np.sin(np.pi*u)**2*np.sin(2*np.pi*(70*t+200*t*u))
    elif name=='air':a=np.sin(np.pi*u)**3*np.convolve(rng.normal(size=len(t)),np.hanning(40),'same')/12
    elif name=='bed':a=np.sin(np.pi*u)*sum(np.sin(2*np.pi*t*hz) for hz in [110,164.81,220.25,277.18,329.63])/5
    else:raise ValueError(name)
    assert not Path(out).exists()
    sf.write(out,np.clip(a*.45,-1,1),48000)
def recipe(key):
    from difflib import get_close_matches
    items={v['id']:v for v in json.load(open('library/catalog.json'))}
    if key not in items:raise ValueError('Unknown recipe. Try ./studio refs or '+', '.join(get_close_matches(key,items)))
    v=items[key]
    result = {k:v.get(k) for k in ['file','useFor','durationInFrames','props','pairsWith']}
    if len(json.dumps(result)) > 1800:
        result['props'] = 'See library/catalog.json, id=' + key
    print(json.dumps(result,ensure_ascii=False))

from functools import lru_cache
@lru_cache(maxsize=1)
def sentence_encoder():
    import onnxruntime as ort,numpy as np
    from tokenizers import Tokenizer
    import hashlib
    ort.disable_telemetry_events()
    tok=Tokenizer.from_file('models/search/tokenizer.json')
    tok.enable_padding();tok.enable_truncation(max_length=96)
    opts=ort.SessionOptions();opts.intra_op_num_threads=4
    model=ort.InferenceSession('models/search/model_quantized.onnx',opts,providers=['CPUExecutionProvider'])
    def embed(strings):
        batch=tok.encode_batch(strings)
        mask=np.array([x.attention_mask for x in batch],dtype=np.int64)
        output=model.run(None,dict(input_ids=np.array([x.ids for x in batch],dtype=np.int64),attention_mask=mask,token_type_ids=np.zeros_like(mask)))[0]
        vec=(output*mask[:,:,None]).sum(1)/mask.sum(1)[:,None]
        return (vec/np.linalg.norm(vec,axis=1,keepdims=True)).astype('float32')
    return embed

def similar(*args):
    import numpy as np,hashlib
    embed=sentence_encoder()
    if args[0].endswith('.json'):
        words=json.loads(Path(args[0]).read_text())
        rows=[f'{words[i][0]}s '+ ' '.join(w[2].strip() for w in words[i:i+35]) for i in range(0,len(words),25)]
        args=args[1:]
    else:
        rows=[v['id']+' '+v['title']+' '+v['useFor'] for v in json.load(open('library/catalog.json'))]
        for file in ('profiles','shots','local'):
            p=Path('library/'+file+'.tsv')
            if p.exists():rows.extend(' '.join(row.split('\t')[:2]) if file=='local' else row for row in p.read_text().splitlines())
    if not rows:return
    cache=Path('.cache')/(hashlib.sha256(json.dumps(rows).encode()).hexdigest()+'.npy')
    if not cache.exists():np.save(cache,np.vstack([embed(rows[i:i+16]) for i in range(0,len(rows),16)]))
    scores=np.load(cache)@embed([' '.join(args)])[0]
    for i in np.argsort(-scores)[:5]:print(f'{scores[i]:.2f}',rows[i][:220])
