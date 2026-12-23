"""Editorial labels describe framing and potential uses. Energy is measured, never heard."""
import json,re
from pathlib import Path

def catalog():
    path=Path('library/facets.tsv')
    result={}
    if not path.is_file():return result
    for row in path.read_text().splitlines():
        key,*parts=row.split('\t')
        if key in result:raise ValueError('Duplicate study facet row')
        result[key]=dict(zip(('genre','camera','material','movement','mood','problem'),parts,strict=True))
    return result

def sounds(changes,rises):
    values={round((rise-cut)*1000) for rise in rises or [] for cut in changes or [] if abs(rise-cut)<=.15}
    if not changes or not rises:return 'unmeasured'
    tags={'early' if x< -40 else 'late' if x>40 else 'near' for x in values}
    return ' '.join(sorted(tags)) or 'separate'

def split(query):
    filters={};terms=[]
    for bit in query.split():
        if '=' not in bit:terms.append(bit);continue
        k,v=bit.lower().split('=',1)
        if k not in ('genre','camera','material','movement','mood','problem','sound','under') or not v:
            raise ValueError('Use genre, camera, material, movement, mood, problem, sound or under')
        if k in filters:raise ValueError('Each facet can be used once')
        if k=='under':
            if not re.fullmatch(r'\d+(?:\.\d+)?s?',v):raise ValueError('Use under=7s')
            v=float(v.rstrip('s'))
        filters[k]=v
    return ' '.join(terms),filters

def matches(row,filters):
    for k,v in filters.items():
        if k=='under':
            if round(row['range_s'][1]-row['range_s'][0],6)>=v:return False
        elif v not in row['facets'].get(k,'').split():return False
    return True

def vocabulary():
    values={}
    for row in catalog().values():
        for key,tags in row.items():values.setdefault(key,set()).update(tags.split())
    return dict({key:sorted(tags) for key,tags in values.items()},sound=['early','late','near','separate','unmeasured'],under='seconds, exclusive')

if __name__=='__main__':print(json.dumps(vocabulary(),indent=2))
