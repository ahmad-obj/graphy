"""Synthetic isolated-word regression. Only aggregate measurements leave memory."""
import re,subprocess
import numpy as np
from faster_whisper import WhisperModel
from kokoro_onnx import Kokoro
from cuecheck import review
from align import suggest

synth=Kokoro('models/models/kokoro-v1.0.onnx','models/voices/voices-v1.0.bin')
model=WhisperModel('models/whisper-tiny.en',device='cpu',compute_type='int8',cpu_threads=3)
for voice in ['af_heart','am_michael']:
    truth={}
    pcm=np.zeros(8000,dtype='float32')
    for i,label in enumerate('camera window music paper button garden picture yellow'.split()):
        wave,rate=synth.create(label+'.',voice=voice,speed=1,lang='en-us')
        x=np.frombuffer(subprocess.check_output(['ffmpeg','-v','error','-f','f32le','-ar',str(rate),'-i','-','-ar','16000','-f','f32le','-'],input=wave.astype('float32').tobytes()),np.float32)
        active=np.flatnonzero(abs(x)>.01)
        truth[label]=(len(pcm)+active[0])/16000
        pcm=np.concatenate([pcm,x[:active[-1]+1],np.zeros(4000+i*700,dtype='float32')])
    for noise in [0,.008]:
        y=pcm+np.random.default_rng(11).normal(0,noise,pcm.shape).astype('float32')
        segments,_=model.transcribe(y,language='en',word_timestamps=True)
        starts={}
        for s in segments:
            for w in s.words:
                starts.setdefault(re.sub('[^a-z]','',w.word.lower()),w.start)
        check=review(y,[[v,v+1] for v in starts.values()]);print("quiet starts flagged",check["quiet_starts"],"of",check["checked"])
        ctc=suggest(y,list(truth))
        errors=[abs(r['at_s']-t) for r,t in zip(ctc,truth.values())]
        print('CTC median and worst absolute ms',round(1000*np.median(errors)),round(1000*max(errors)),'within 80 ms',sum(e<=.08 for e in errors),'min support',min(r['support'] for r in ctc))
        raw=[];candidate=[]
        for label,t in truth.items():
            if label not in starts:continue
            a=starts[label]
            raw.append(abs(t-a))
            # Try a sustained energy rise near the inferred boundary, never force one.
            lo=max(0,int((a-.14)*16000))
            block=y[lo:lo+16000]
            rms=np.sqrt(np.mean(block[:len(block)//160*160].reshape(-1,160)**2,axis=1))
            k=next((k for k in range(len(rms)-2) if min(rms[k:k+3])>.015),None)
            corrected=a if k is None else lo/16000+.01*k
            candidate.append(abs(t-corrected))
        print(voice,'noise',noise,'recognized',len(raw),'of',len(truth),'total hypotheses',len(starts))
        for name,errors in [('raw',raw),('energy',candidate)]:
            if errors:print(name,'median and worst absolute ms',round(1000*np.median(errors)),round(1000*max(errors)),'within 80 ms',sum(e<=.08 for e in errors))
        assert raw
