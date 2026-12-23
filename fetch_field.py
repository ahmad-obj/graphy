"""Install only pinned, verified Freesound audio previews, no accounts or scripts."""
import hashlib,json,os,re,subprocess,tempfile
from pathlib import Path
import soundfile as sf
from editor import ff
def digest(path):
    with path.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()

def install():
    folder=Path('models/field')
    folder.mkdir(exist_ok=True,parents=True)
    rows=[]
    for source in json.loads(Path('research/field-sounds.json').read_text()):
        key=source['id'];expected=source['digest'];link=source['media']
        if not (key.isdigit() and source['license']=='CC0-1.0' and re.fullmatch('[a-f0-9]{64}',expected) and re.fullmatch(r'https://cdn\.freesound\.org/previews/\d+/'+key+r'_\d+-hq\.mp3',link)):
            raise ValueError('Unexpected field audio manifest entry')
        path=folder/(expected+'.mp3')
        if not path.exists():
            local=Path('.cache/audiochoices')/(key+'.mp3')
            with tempfile.TemporaryDirectory(dir=folder) as temp:
                pending=Path(temp)/'media.mp3'
                if local.exists() and digest(local)==expected:pending.write_bytes(local.read_bytes())
                else:subprocess.run(['curl','--fail','--silent','--show-error','--retry','2','--max-time','180',link,'-o',str(pending)],check=True)
                if digest(pending)!=expected:raise ValueError('Changed audio preview '+key)
                ff('-xerror','-i',pending,'-f','null','-')
                os.replace(pending,path)
        if digest(path)!=expected:raise ValueError('Changed audio '+key)
        data=sf.info(path)
        if data.duration<5 or data.channels not in (1,2):raise ValueError('Unusable media '+key)
        rows.append(dict(source,src=str(path),pack='Freesound '+source['tags'],rate=data.samplerate,
                         channels=data.channels,seconds=round(data.duration,3),quality='lossy HQ MP3 preview. Check original and rights before delivery.'))
    with tempfile.NamedTemporaryFile(dir=folder,mode='w',delete=False) as out:json.dump(rows,out)
    os.replace(out.name,folder/'index.json')
    print(len(rows),'pinned previews,',round(sum(r['seconds'] for r in rows),1),'seconds')
if __name__=='__main__':install()
