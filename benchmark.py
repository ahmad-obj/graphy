from editor import *
import time
source=P('examples/cut/master-1-end-v2.mp4').resolve()
cases={'talking':[2,2],'education':[1,2,1],'luxury':[3,2],'sports':[.4,.6,.5,1],'cinema':[2,3],'saas':[2,1,2],'podcast':[4],'documentary':[3,2,3],'music':[.5]*8,'long':[5]*36,'reference':[2,2,2],'revision':[1,2],'vlog':[2,1,3]}
def bench():
    with tempfile.TemporaryDirectory() as d:
        for name,lengths in cases.items():
            shots=[dict(src=str(source),seconds=t,**({'title':'Example'} if name=='education' else {}),**({'speed':1.5} if name=='sports' else {})) for t in lengths]
            data=dict(size=[360,640] if name in ['talking','sports','podcast'] else [640,360],fps=30,shots=shots)
            if name=='reference':data['subs']=str(source.parent/'voice.srt')
            p=P(d)/'edit.json';save(p,data)
            start=time.monotonic();f=render(p,True);cold=time.monotonic()-start
            if name=='revision':
                shots[-1]['grade']='mono';save(p,data)
            start=time.monotonic();f=render(p,True);warm=time.monotonic()-start
            ff('-xerror','-i',f,'-f','null','-')
            assert abs(duration(f)-sum(lengths))<.15,(name,duration(f))
            print(name,sum(lengths),round(cold,3),round(warm,3),sep='\t',flush=True)
if __name__=='__main__':bench()
