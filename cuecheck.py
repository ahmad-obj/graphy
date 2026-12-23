"""Find suspicious word starts on isolated dialogue. Does not output transcript text."""
import json,math,subprocess,sys
from pathlib import Path
import numpy as np

def review(signal,rows,offset=0):
    if len(signal)<1600:raise ValueError('Need at least 100 ms of audio')
    level=np.sqrt(np.mean(signal[:len(signal)//160*160].reshape(-1,160)**2,axis=1))
    floor=float(np.percentile(level,10))
    threshold=max(.012,3*floor)
    active=level>threshold
    # Require 30 ms activity after a 150 ms quiet gap. Ignore isolated spikes.
    rises=[]
    last=-100
    for i in np.flatnonzero(active):
        if i-last>15 and active[i:i+3].sum()==3:rises.append(int(i))
        last=i
    flags=[]
    checked=0
    for index,row in enumerate(rows,1):
        start,end=map(float,row[:2])
        if not (math.isfinite(start) and math.isfinite(end) and 0<=start<=end):
            raise ValueError('Invalid word interval')
        frame=round((start-offset)*100)
        if not 0<=frame<len(level):continue
        checked+=1
        if active[max(0,frame-5):frame+9].any():continue
        stop=min(frame+100,round((end-offset)*100)+8)
        rise=next((i for i in rises if frame<i<=stop),None)
        flags.append(dict(word_number=index,start_s=start,next_activity_s=None if rise is None else round(offset+rise/100,3)))
    return dict(status='review only',checked=checked,quiet_starts=len(flags),first_flags=flags[:12],
                signal_warning='no sustained onset or low contrast' if not rises else None,
                limits='Isolated dialogue only. Continuous speech, breaths, music and noise can hide errors. Inspect by ear.')
if __name__=='__main__':
    if not 3<=len(sys.argv)<=5:sys.exit('Usage: ./studio cuecheck AUDIO WORDS.json [START LENGTH]')
    start=float(sys.argv[3]) if len(sys.argv)>3 else 0
    length=float(sys.argv[4]) if len(sys.argv)>4 else 60
    if not (math.isfinite(start) and start>=0 and 0<length<=180):sys.exit('Use a positive window up to 180 seconds')
    data=subprocess.check_output(['ffmpeg','-v','error','-ss',str(start),'-i',sys.argv[1],'-t',str(length),'-ac','1','-ar','16000','-f','f32le','-'])
    print(json.dumps(review(np.frombuffer(data,np.float32),json.loads(Path(sys.argv[2]).read_text()),start),indent=2))
