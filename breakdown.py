"""Small private reference notes with measured and inferred timing kept separate."""
from pathlib import Path
import json,sys

def notes():
    p=Path('library/annotations.json')
    return json.loads(p.read_text()) if p.is_file() else {}

def detail(key,start=None):
    from guide import cards
    index=notes()
    available=cards(key,limit=None)
    options=[]
    for card in available:
        if card['id']!=key.upper():continue
        a,b=card['range_s']
        if start is not None and a!=float(start):continue
        note=index.get(f"{card['id']}@{a:g}")
        if not note:continue
        rises=card['energy_rises'] or []
        events=[]
        for t in card['frame_changes'] or []:
            if rises:
                closest=min(rises,key=lambda s:abs(s-t))
                if abs(closest-t)<=.15:events.append(dict(picture_change_s=t,energy_rise_s=closest,relative_ms=round(1000*(closest-t))))
        options.append(dict(id=card['id'],range_s=[a,b],rights=card['rights'],playback=card['playback'],strip=card['strip'],
                            inspection='5 fps samples, no listening or normal-speed signoff',
                            observed=note['beats'],inferred=note['inference'],nearby_peaks=events,
                            limit='Within 150 ms, negative means earlier energy. Neither a cut nor an intentional cue is established.',
                            adaptation=note['adapt'],check=note['test']))
    if len(options)==1:return options[0]
    return dict(status='choose start' if options else 'no detailed annotation',starts=[r['range_s'][0] for r in options])

if __name__=='__main__':
    if not 2<=len(sys.argv)<=3:sys.exit('Usage: ./studio breakdown ID [START]')
    print(json.dumps(detail(*sys.argv[1:]),indent=2))
