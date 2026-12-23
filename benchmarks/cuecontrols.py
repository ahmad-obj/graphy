"""Known onset, correct timing control, silence, offset, bounded output and privacy."""
import tempfile,subprocess,json
from pathlib import Path
import numpy as np
import soundfile as sf
with tempfile.TemporaryDirectory() as folder:
    source=Path(folder)/'fixture.wav'
    words=source.with_suffix('.json')
    pcm=np.zeros(48000)
    pcm[24000:32000]=.2*np.sin(2*np.pi*330*np.arange(8000)/16000)
    sf.write(source,pcm,16000)
    rows=[[.2,.4,'hidden'],[1.1,1.9,'hidden'],[1.5,1.9,'hidden']]
    words.write_text(json.dumps(rows))
    def run(offset,length):
        output=subprocess.check_output(['./studio','cuecheck',str(source),str(words),str(offset),str(length)])
        assert b'hidden' not in output and json.loads(words.read_text())==rows
        return json.loads(output)
    r=run(1,1.2)
    assert r['checked']==2 and r['quiet_starts']==1 and r['first_flags']==[dict(word_number=2,start_s=1.1,next_activity_s=1.5)]
    assert run(0,1)['signal_warning']
    rows=[[.1,.3,'hidden']]*19
    words.write_text(json.dumps(rows))
    assert len(run(0,1)['first_flags'])==12
    print('PASS early onset flagged, aligned control retained, silence warned, bounded output, text omitted, input unchanged')
