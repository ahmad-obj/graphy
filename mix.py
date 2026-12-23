"""Audio envelopes use seconds relative to the stem's in point."""
def expression(points,t='t'):
    p=[(float(a),float(b)) for a,b in points]
    if not p or any(b[0]<=a[0] for a,b in zip(p,p[1:])):raise ValueError('Keyframes require increasing times')
    expr=str(p[-1][1])
    for (x,a),(y,b) in reversed(list(zip(p,p[1:]))):
        expr=f'if(lt({t},{y}),{a}+({b-a})*({t}-{x})/{y-x},{expr})'
    return f'if(lt({t},{p[0][0]}),{p[0][1]},{expr})'

def lane(layer,idx,at,available):
    skip=max(0,-at)
    full=min(float(layer.get('seconds',available)),available)
    length=full-skip
    if length<=0:return
    chain=[f'atrim=duration={length}',f'asetpts=PTS-STARTPTS','aresample=48000']
    env=layer.get('envelope',[[0,1]])
    gain=expression(env,f'(t+{skip})')
    for key in ['fade_in','fade_out']:
        d=min(float(layer.get(key,0)),full)
        if d>0:
            term=f'(t+{skip})/{d}' if key=='fade_in' else f'({length}-t)/{d}'
            gain+=f'*clip({term},0,1)'
    chain+=[f"volume='{float(layer.get('gain',1))}*{gain}':eval=frame",f'adelay={round(max(at,0)*1000)}:all=1']
    return f'[{idx}:a]'+','.join(chain)+f'[a{idx}]'
