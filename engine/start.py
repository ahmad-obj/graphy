"""Copy only the selected working files into a new directory."""
import argparse
import json
import os
from pathlib import Path
from shutil import copyfile

DESIGNS = ('meridian', 'drift', 'helix')
FILES = {
    'stage': ['motion/stage.json'],
    'press': ['motion/html/index.html', 'motion/html/gsap.min.js'],
    'cards': ['motion/index.jsx', 'templates/cards.json'],
}

def start(name, dest):
    dest.mkdir(parents=True)
    if name in DESIGNS:
        for filename in ('design.py', 'settings.json'):
            copyfile(Path('templates', name, filename), dest / filename)
        copyfile('templates/render_design.py', dest / 'render_design.py')
    elif name == 'cut':
        src = Path('examples/cut/edit.json')
        data = json.loads(src.read_text())
        data['version'] = 2
        for item in data['shots'] + data['audio']:
            item['src'] = os.path.relpath(src.parent / item['src'], dest)
        (dest / 'edit.json').write_text(json.dumps(data, indent=2))
    else:
        for src in FILES[name]:
            copyfile(src, dest / Path(src).name)
    print(dest)

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('name', choices=[*DESIGNS, *FILES, 'cut'])
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    try:
        start(args.name, args.directory)
    except OSError as exc:
        parser.error(str(exc))
