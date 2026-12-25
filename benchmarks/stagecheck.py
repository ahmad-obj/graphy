"""Run with PYTHONPATH=engine .venv/bin/python benchmarks/stagecheck.py."""
import json, tempfile, subprocess
from pathlib import Path
import numpy as np
from PIL import Image
from editor import ff, render, save
from composite import layer

def stage(src,out,mode='draft',reject=False):
    p=subprocess.run(['./studio','stage',src,out,mode],capture_output=True,text=True)
    if reject:
        assert p.returncode and 'changed or incomplete' in p.stderr,p.stderr
    else:
        assert not p.returncode,p.stderr
    return p.stdout

def decode(file,fmt):
    return subprocess.check_output(['ffmpeg','-v','error','-i',file,'-pix_fmt',fmt,'-f','rawvideo','-'])

with tempfile.TemporaryDirectory() as tmp:
    p=Path(tmp)
    src=Path('motion/stage.json')
    out=p/'draft'
    assert 'Built' in stage(src,out)
    assert 'Reused' in stage(src,out)
    frames=np.frombuffer(decode(out/'pass.mov','rgba'),np.uint8).reshape(10,180,320,4)
    for i,f in enumerate(frames):
        assert np.array_equal(f,np.asarray(Image.open(out/f'frame{i+1:04}.png')))
        assert f[0,0,3]==0 and f[:,:,3].max()==255
    assert np.count_nonzero(frames[0]!=frames[-1])>3000
    print('PASS ten exact RGBA frames, visible motion, intact pass reuse',flush=True)
    check="""import bpy
s=bpy.context.scene
def sample(i):
    s.frame_set(i)
    return (s.camera.location.x,bpy.data.objects['Inset'].matrix_world.translation.x,bpy.data.lights['Strip'].energy,bpy.data.materials['Channel'].node_tree.nodes.get('Math').inputs[1].default_value)
a,b=sample(1),sample(10)
assert all(y>x for x,y in zip(a,b)),(a,b)
"""
    subprocess.run(['blender','-b','--disable-autoexec',out/'stage.blend','--python-exit-code','1','--python-expr',check],check=True)
    print('PASS reopened keyed camera, inherited pivot, light and shader')
    ff('-f','lavfi','-i','color=blue:s=320x180:r=30:d=1','-f','lavfi','-i','sine=f=333:d=1','-c:v','libx264','-c:a','aac',p/'base.mp4')
    save(p/'edit.json',dict(fps=30,size=[320,180],shots=[dict(src='base.mp4',seconds=1)]))
    save(p/'config.json',dict(at=0,seconds=10/30,width=1,keys=[[0,.5,.5,0]]))
    layer(p/'edit.json',p/'new.json',1,out/'pass.mov',p/'config.json')
    master=render(p/'new.json',False)
    base=np.frombuffer(decode(master,'rgb24'),np.uint8).reshape(30,180,320,3)
    assert base[:,0,0,2].min()>220 and base[0,90,160,2]<180 and base[-1,90,160,2]>220
    print('PASS Graphy layer over blue and timed exit',flush=True)
    (out/'pass.mov').write_bytes(b'broken')
    stage(src,out,reject=True)
    mesh=p/'insert.obj'
    mesh.write_text('v -1 0 -1\nv 1 0 -1\nv 0 0 1\nf 1 2 3\n')
    spec=json.loads(src.read_text())
    spec.update(frames=1,tracks={},camera={},objects=[dict(name='Insert',obj=mesh.name)],samples=8)
    spec['lights']=spec['lights'][:1]
    save(p/'obj.json',spec)
    stage(p/'obj.json',p/'master','master')
    assert Image.open(p/'master/frame0001.png').getchannel('A').getbbox()
    mesh.write_text(mesh.read_text().replace('0 0 1','0 0 2'))
    stage(p/'obj.json',p/'master','master',True)
    print('PASS OBJ master smoke, refused damaged pass and revised mesh')
