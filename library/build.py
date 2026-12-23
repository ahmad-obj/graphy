from pathlib import Path
import json, os

os.chdir(Path(__file__).parent)
rows = []
if Path('catalog.json').is_file():
    for v in json.load(open('catalog.json')):
        key = v['id']
        file = Path('opus/gallery/' + key + '.jpg')
        rows.append(['Motion', v['title'], str(file) if file.exists() else '', key, v['category'] + ' · ' + ', '.join(v['tags']), v['useFor']])
if Path('titles.tsv').is_file():
    for line in Path('titles.tsv').read_text().splitlines():
        if not line.strip():
            continue
        title, kind, url = line.split('\t')
        rows.append(['Titles', title, '', url, kind, 'Art of the Title · study only'])
if Path('shots.tsv').is_file():
    for line in Path('shots.tsv').read_text().splitlines():
        if not line.strip():
            continue
        kind, title, url = line.split('\t')
        rows.append(['Shots', title, '', url.removeprefix('library/'), kind, 'Shotcraft · open recipe'])
if Path('profiles.tsv').is_file():
    for line in Path('profiles.tsv').read_text().splitlines():
        if not line.strip():
            continue
        title, guide, check = line.split('\t')
        rows.append(['Direction', title, '', '', guide, check])
template = Path('gallery.template').read_text()
Path('index.html').write_text(template.replace('DATA_HERE', json.dumps(rows).replace('<', '\\u003c')))
