from guide import brief, cards, routes
from pathlib import Path

def test():
    rows = Path('library/routes.tsv').read_text().splitlines()
    for line in rows:
        k, aliases, *args = line.split('|')
        assert k in [r['route'] for r in routes(aliases)], k
    leads = {}
    for row in rows:
        name = row.split('|')[0]
        route = next(v for v in routes(name) if v['route'] == name)
        if route['study']:
            continue
        lead = route['lead']
        assert 'no reuse' in lead['status'] and lead['url'].startswith('https://') and len(lead['inspect']) > 60
        leads[name] = lead['url']
    assert len(set(leads.values())) == len(leads) == 7
    print(len(rows), 'routes and 7 public genre leads verified')
    for q, want in [('vertical software tutorial', {'education', 'screen'}), ('quiet documentary', {'documentary', 'cinema'}), ('sports reel', {'short', 'sports'}), ('vlog travel chapter', {'vlog', 'essay'})]:
        got = {r['route'] for r in brief(q)['routes']}
        print(q, got)
        assert got == want
    assert brief('vertical software tutorial')['format_checks']
    assert brief('replace a title')['mode'] == 'revision'
    assert isinstance(cards('anything'), list)

if __name__ == '__main__':
    test()
