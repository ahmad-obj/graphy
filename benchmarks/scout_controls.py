"""No model loads. Exercise temporal and compositional invariants."""
from pathlib import Path
import numpy as np
from perception import flow
from scout import motion_run,candidates,crop_risk
rng=np.random.default_rng(391)
a=rng.integers(0,256,(240,320),dtype='uint8')
for dx,expected in [(-6,'left'),(7,'right')]:
    frames=[np.roll(a,k*dx,axis=1) for k in range(3)]
    frames.extend([np.zeros_like(a),rng.integers(0,256,a.shape,dtype='uint8')])
    rows=[dict(at=.25+i*.5,motion=flow(frames[i-1] if i else None,f),faces=[],labels=[],image=f'{i}.jpg') for i,f in enumerate(frames)]
    assert not motion_run(rows,1,expected) and motion_run(rows,2,expected)
    assert not motion_run(rows,3,expected) and not motion_run(rows,4,expected)
    data=dict(samples=rows,step=.5,start=0,end=2.5,duration=2.5,aspect=16/9,visual=False)
    matched=candidates('motion='+expected,data,Path('.'),[])
    assert [m['sample_s'] for m in matched]==[1.25]
    assert not candidates('van motion='+expected,data,Path('.'),[])
    rows[1]['faces']=[[.1,.2,.2,.2]]
    rows[2]['labels']=[dict(text='42',box=[0,.1,.15,.35],verify_number=True)]
    hit=candidates('42',data,Path('.'),[])[0]
    assert 'check digits' in hit['risks'] and 'face detection lost or cut' in hit['risks']
    assert any('crop' in risk for risk in hit['risks'])
    assert not crop_risk([[.45,.1,.1,.15]],16/9)
    assert not candidates('red 42',data,Path('.'),[])
    assert candidates('red 42',data,Path('.'),[[1.28,1.42,'red']])[0]['reason']==['screen','speech']
print('PASS two directions, single shift rejected, cut and blank, motion plus missing object, detection loss, box crop, digits, mixed sources')
