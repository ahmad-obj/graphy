"""Build a local, immutable Cycles pass from Graphy motion keys."""
import argparse, hashlib, json, os, shutil, subprocess, tempfile
from pathlib import Path
from PIL import Image

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def run(*cmd):
    result = subprocess.run(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if result.returncode:
        raise SystemExit(result.stdout[-1800:] or f'{cmd[0]} exited {result.returncode}')
    return result.stdout

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('scene', type=Path)
    parser.add_argument('out', type=Path)
    parser.add_argument('quality', choices=['draft','master'], nargs='?', default='draft')
    args = parser.parse_args()
    dst = args.out.absolute()
    src = args.scene.read_bytes()
    spec = json.loads(src)
    fps = spec['fps']
    w,h = spec['size']
    if not all(type(n) is int and 1 <= n <= limit for n,limit in [(fps,120),(w,8192),(h,8192)]) or min(w,h)<16:
        raise ValueError('Use integer fps 1–120 and dimensions 16–8192')
    scale = min(1,480/max(w,h)) if args.quality=='draft' else 1
    size = [max(1,round(n*scale)) for n in (w,h)]
    version = run('blender','--version').splitlines()[:6]
    deps = {s:digest(Path(s)) for s in ('engine/stage.py','motion/stage.py','motion/bake.mjs','motion/score.mjs')}
    meshes = {}
    for obj in spec['objects']:
        if 'obj' in obj:
            if "meshfile" in obj:
                raise ValueError("meshfile is reserved")
            path = args.scene.parent / obj['obj']
            if not path.is_file() or path.suffix.lower()!='.obj':
                raise ValueError('Expected a local OBJ mesh')
            meshes[obj['obj']] = path.read_bytes()
    inputs = dict(scene=hashlib.sha256(src).hexdigest(), blender=version, code=deps,
                  meshes={k:hashlib.sha256(v).hexdigest() for k,v in meshes.items()},
                  quality=args.quality, size=size, ffmpeg=run('ffmpeg','-version').splitlines()[0])
    if dst.exists():
        if (dst/'manifest.json').is_file():
            old = json.loads((dst/'manifest.json').read_text())
            if old['inputs']==inputs and old['outputs'] and all((dst/k).is_file() and digest(dst/k)==v for k,v in old['outputs'].items()):
                print('Reused',dst/'pass.mov')
                return
        raise ValueError('Pass changed or incomplete. Choose a new output directory.')
    dst.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dst.parent) as temp:
        work = Path(temp).resolve()
        (work/'source.json').write_bytes(src)
        for i,(name,data) in enumerate(meshes.items()):
            local = f'mesh{i}.obj'
            (work/local).write_bytes(data)
            for obj in spec['objects']:
                if obj.get('obj')==name and 'meshfile' not in obj:
                    obj['meshfile']=local
        spec.update(size=size, quality=args.quality)
        (work/'scene.json').write_text(json.dumps(spec))
        run('node','motion/bake.mjs',work/'scene.json',work/'keys.json')
        run('blender','-b','--factory-startup','--disable-autoexec','-t','4','--python-exit-code','1',
            '--python','motion/stage.py','--',work)
        run('ffmpeg','-v','error','-framerate',str(fps),'-start_number','1','-i',work/'frame%04d.png',
            '-c:v','qtrle','-pix_fmt','argb',work/'pass.mov')
        count = spec['frames']
        strip = Image.new('RGB',(size[0]*min(count,5),size[1]),'#363636')
        for i in range(min(count,5)):
            with Image.open(work/f'frame{1+round(i*(count-1)/max(1,min(count,5)-1)):04d}.png') as im:
                strip.paste(im,(i*size[0],0),im.getchannel('A'))
        strip.thumbnail((1600,480))
        strip.save(work/'proof.jpg',quality=94)
        outputs = {f.name:digest(f) for f in work.iterdir() if f.is_file()}
        (work/'manifest.json').write_text(json.dumps(dict(inputs=inputs,outputs=outputs),indent=2))
        os.rename(work,dst)
    print('Built',dst/'pass.mov')

if __name__=='__main__':
    try:
        main()
    except (ValueError,KeyError,TypeError,OSError) as error:
        raise SystemExit(str(error))
