"""Local study coverage. No remote requests, inferred creator names or output paths."""
from datetime import date
from pathlib import Path
from collections import defaultdict
import json, os, re, tempfile
from urllib.parse import urlsplit
from facets import catalog
from breakdown import notes
from refmedia import ROOT, available
from desk import cards

def pointer_counts():
    sources = defaultdict(set)
    works = defaultdict(set)
    titlefile = Path('library/titles.tsv')
    if not titlefile.exists():
        return None
    rows = titlefile.read_text().splitlines()
    for line in rows:
        if not line.strip():
            continue
        title, kind, url = line.split('\t')
        parsed = urlsplit(url)
        source = parsed.netloc.lower().removeprefix('www.') + parsed.path.rstrip('/')
        work = ' '.join(re.findall(r'\w+', title.casefold()))
        sources[source].add(work)
        works[work].add(source)
    return dict(
        rows=len(rows),
        distinct_source_paths=len(sources),
        title_groups=len(works),
        title_collisions=sum(len(v) > 1 for v in works.values()),
        shared_source_paths=sum(len(v) > 1 for v in sources.values()),
    )

def audit(write=False):
    entries = {}
    by_digest = defaultdict(list)
    links = set()
    today = date.today().isoformat()
    for f in sorted(ROOT.glob('[IYSV][0-9][0-9]/stats.json')):
        data = json.loads(f.read_text())
        key = f.parent.name
        if not data.get('sha256') or not available(key):
            continue
        path = Path(data['source'][0])
        token = re.search(r'\[([A-Za-z0-9_-]{11})\]$', path.stem)
        hint = None
        if token and key[0] in ('Y', 'I'):
            hint = ('https://www.youtube.com/watch?v=' if key.startswith('Y') else 'https://www.instagram.com/p/') + token[1]
            links.add(hint)
        entries[key] = dict(
            sha256=data['sha256'],
            locator_hint=hint,
            locator_status='filename only' if hint else 'unknown',
            creator=None,
            publication_date=None,
            reviewed_date=today,
            rights='private study only',
            reuse=False,
        )
        by_digest[data['sha256']].append(key)
    if write:
        if not entries:
            raise ValueError('No pinned originals available')
        dest = ROOT / 'source-hints.json'
        with tempfile.NamedTemporaryFile('w', dir=ROOT, delete=False) as tmp:
            json.dump(entries, tmp, indent=2)
        os.replace(tmp.name, dest)
    ranges = [f"{key}@{float(span.split('-')[0]):g}" for key, span, *_ in cards()]
    techniques = set()
    mapped = set()
    transfer = Path('library/transfer.tsv')
    if transfer.is_file():
        for row in transfer.read_text().splitlines():
            if not row.strip():
                continue
            key, start, tags, *_ = row.split('|')
            mapped.add(f'{key}@{float(start):g}')
            techniques.update(t.strip().casefold() for t in tags.split(',') if t.strip())
    ann = notes()
    index = set(ranges)
    return dict(
        private_studies=dict(
            distinct_file_digests=len(by_digest),
            pinned_ids=len(entries),
            locator_hints=len(links),
            verified_creators=0,
            verified_dates=0,
            cleared_for_reuse=0,
            sampled_ranges=len(index),
            sampled_ids=len({x.split('@')[0] for x in index}),
            beat_notes=len(ann),
            distinct_technique_labels=len(techniques),
            ranges_with_filters=len(catalog()),
        ),
        title_pointers=pointer_counts(),
        interpretation='Byte identity is not work identity. Catalog titles, recipes, labels and clearance require separate review.',
    )

if __name__ == '__main__':
    import sys
    if sys.argv[1:] not in ([], ['--save-hints']):
        sys.exit('Use ./studio coverage [--save-hints]')
    print(json.dumps(audit(len(sys.argv) > 1), indent=2))
