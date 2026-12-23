"""Local English CTC alignment. Suggestions only. Audio and text remain local."""
import hashlib,json,re,sys,subprocess
from pathlib import Path
from functools import lru_cache
import numpy as np
import onnxruntime as ort

@lru_cache(maxsize=1)
def load(folder):
    base=Path(folder)
    for name,expected in [('model.onnx','cd5040c147381580ed73258143dd8e0c28e800a09e74ee42ee2b3e8cb4d760a3'),
                          ('vocab.json','4178db26b3c7570f6a47f14ac6a1c7b32950b8c2800fb097287e53776934f1c5')]:
        with (base/name).open('rb') as f:
            if hashlib.file_digest(f,'sha256').hexdigest()!=expected:raise ValueError('Alignment model failed integrity check')
    opt=ort.SessionOptions()
    opt.intra_op_num_threads=3
    ort.disable_telemetry_events()
    return ort.InferenceSession(str(base/'model.onnx'),sess_options=opt,providers=['CPUExecutionProvider']),json.loads((base/'vocab.json').read_text())

def path(logits,labels):
    # Alternate blank and character states. A repeated letter needs a blank.
    n=len(logits)
    ids=np.zeros(2*len(labels)+1,dtype=int)
    ids[1::2]=labels
    m=len(ids)
    if not labels or len(labels)>n:raise ValueError('Impossible transcript length')
    skip=np.zeros(m,dtype=bool)
    skip[2:]=(ids[2:]!=0)&(ids[2:]!=ids[:-2])
    delta=np.full((3,m),-np.inf)
    delta[0,0]=0
    back=np.empty((n,m),np.int8)
    for t,frame in enumerate(logits):
        prev=delta[0].copy()
        delta[1,1:]=prev[:-1]
        delta[2,2:]=prev[:-2]
        delta[2,~skip]=-np.inf
        back[t]=delta.argmax(0)
        delta[0]=delta.max(0)+frame[ids]
    k=m-2+int(delta[0,-1]>delta[0,-2])
    if not np.isfinite(delta[0,k]):raise ValueError('Impossible alignment')
    states=np.empty(n,dtype=int)
    for t in range(n-1,-1,-1):
        states[t]=k
        k-=int(back[t,k])
    return states

def suggest(signal,words,folder='models/ctc'):
    if not .2<=len(signal)/16000<=30:raise ValueError('Use a 0.2–30 second excerpt')
    if not np.isfinite(signal).all() or signal.std()<.0001:raise ValueError('No usable audio')
    if not words:raise ValueError('No words')
    clean=[]
    for i,w in enumerate(words):
        text=w.strip().replace('’',"'").strip('.,!?":;()[]…“”')
        if not re.fullmatch("[a-zA-Z]+(?:'[a-zA-Z]+)*",text):raise ValueError(f'Spell out English word {i+1} before alignment')
        clean.append(text.upper())
    session,vocab=load(folder)
    normalized=(signal-signal.mean())/np.sqrt(signal.var()+1e-7)
    logits=session.run(None,{'input_values':normalized[None].astype(np.float32)})[0][0]
    labels=[vocab[c] for c in '|'.join(clean)]
    states=path(logits,labels)
    peaks=logits.argmax(1)
    data=[];pos=0
    for i,w in enumerate(clean):
        frames=[np.flatnonzero(states==2*j+1) for j in range(pos,pos+len(w))]
        support=sum(bool((peaks[f]==labels[pos+j]).any()) for j,f in enumerate(frames))
        data.append(dict(word_number=i+1,at_s=round(int(frames[0][0])*.02,3),
                         support=round(support/len(w),2)))
        pos+=len(w)+1
    return data

def report(audio,file,start=0,length=30):
    start,length=float(start),float(length)
    if not (np.isfinite(start) and start>=0 and .2<=length<=30):raise ValueError('Use a nonnegative start and 0.2–30 seconds')
    rows=json.loads(Path(file).read_text())
    selected=[];last=-1
    for i,(a,b,word) in enumerate(rows,1):
        if not (0<=a<=b and np.isfinite(b) and a>=last and isinstance(word,str)):raise ValueError('Expected ordered word triples')
        last=a
        if start<=a<start+length:selected.append((i,a,word))
    if not selected:raise ValueError('No words in requested window')
    pcm=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',audio,'-t',str(length),'-ac','1','-ar','16000','-f','f32le','-']),np.float32)
    if selected[-1][1]>=start+len(pcm)/16000:raise ValueError('Word starts beyond available audio')
    suggestions=suggest(pcm,[w for i,a,w in selected])
    for item,(i,a,w) in zip(suggestions,selected):
        item['word_number']=i
        item['at_s']=round(start+item['at_s'],3)
        item['shift_ms']=round(1000*(item['at_s']-a))
        item['review']=item['support']<.75 or abs(item['shift_ms'])>250
    return dict(status='proposals only, verify every highlight',start_s=start,
                support='fraction of letters backed by acoustic argmax, not confidence',
                flagged=sum(r['review'] for r in suggestions),suggestions=suggestions)

if __name__=='__main__':
    if not 3<=len(sys.argv)<=5:sys.exit('Usage: ./studio align STEM WORDS.json [START LENGTH]')
    try:print(json.dumps(report(*sys.argv[1:])))
    except (ValueError,OSError,subprocess.CalledProcessError) as exc:
        sys.exit(f'Alignment unavailable ({exc}). Check models/ctc and input. Use cuecheck or manual timing.')
