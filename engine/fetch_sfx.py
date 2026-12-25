"""Import data only. Run from Graphy. Verify revision, manifest and archive member paths."""
import hashlib, json, re, sys, subprocess, zipfile, os
from pathlib import Path
import soundfile as sf
REV='34bbe8b525b5ceff3804915ea745532af11f6055'
archive=Path('.cache/lab/sfx.zip')
tree=archive.with_name('tree.json')
def fetch(file,url):
    if not file.is_file():
        file.parent.mkdir(exist_ok=True,parents=True)
        part=file.with_suffix('.part')
        subprocess.run(['curl','-fsSL','--retry','2','--max-time','180',url,'-o',str(part)],check=True)
        part.replace(file)
fetch(archive,'https://codeload.github.com/Mcamento8/open-game-sfx-index/zip/'+REV)
fetch(tree,'https://api.github.com/repos/Mcamento8/open-game-sfx-index/git/trees/'+REV+'?recursive=1')
meta=json.loads(tree.read_bytes())
if meta['sha']!=REV or meta.get('truncated'):raise ValueError('Check the upstream revision')
blobs={r['path']:r['sha'] for r in meta['tree'] if r['type']=='blob'}
rights=dict(line.split('\t') for line in Path('research/pack-pages.tsv').read_text().splitlines())
root=Path('models/sfx');root.mkdir(exist_ok=True,parents=True)
def read(path):
    part=z.getinfo(prefix+path)
    if part.file_size>16_000_000:raise ValueError(path)
    data=z.read(part)
    if hashlib.sha1(f'blob {len(data)}\0'.encode()+data).hexdigest()!=blobs[path]:raise ValueError(path)
    return data
rows=[]
with zipfile.ZipFile(archive) as z:
    if z.comment.decode()!=REV:raise ValueError('Unexpected mirror version')
    prefix=z.namelist()[0].split('/')[0]+'/'
    packs={}
    for line in read('SOURCES.md').decode().splitlines():
        parts=[s.strip() for s in line.split('|')]
        if len(parts)>4 and rights.get(parts[2])=='CC0':
            packs[parts[1]]=(parts[2],parts[4] if parts[1].startswith('oga-') else 'Kenney')
    for path in sorted(blobs):
        if not path.startswith('audio/') or Path(path).suffix.lower() not in ('.ogg','.wav','.flac'):continue
        pack=path.split('/')[1]
        if pack not in packs or '..' in Path(path).parts:continue
        url,author=packs[pack]
        data=read(path);key=hashlib.sha256(data).hexdigest()
        target=root/(key+Path(path).suffix.lower())
        if not target.exists() or hashlib.sha256(target.read_bytes()).hexdigest()!=key:target.write_bytes(data)
        info=sf.info(target)
        rows.append(dict(pack=pack,name=Path(path).stem,creator=author,url=url,license='CC0',src=str(target),seconds=round(info.duration,4),rate=info.samplerate,channels=info.channels))
if len(packs)!=18 or not rows:raise ValueError('Review license records')
index=root/'index.json'
tmp=index.with_suffix('.tmp');tmp.write_text(json.dumps(rows));tmp.replace(index)
print(len(packs),'packs',len(rows),'records',len({x['src'] for x in rows}),'unique files')
