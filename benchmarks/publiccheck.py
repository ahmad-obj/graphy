"""Public release verification tests: CLI ergonomics, setup flags, portability & privacy hygiene."""
import json, os, re, subprocess, tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def run(*cmd, env=None):
    merged = dict(os.environ, **(env or {}))
    return subprocess.run(cmd, cwd=ROOT, env=merged, capture_output=True, text=True)

def test_cli_help():
    for args in (['./studio', '--help'], ['./setup', '--help'], ['./bootstrap', '--help']):
        res = run(*args)
        assert res.returncode == 0, (args, res.stderr)
    # Non-interactive ./setup without flags must refuse to hang and show flags
    res = subprocess.run(['./setup'], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True)
    assert res.returncode == 2 and '--core' in res.stdout and '--all' in res.stdout, (res.returncode, res.stdout)
    print('PASS CLI help and non-interactive wizard guard')

def test_missing_study_index_graceful():
    import guide, breakdown, study_audit
    assert guide.cards('kinetic') == []
    b = guide.brief('vertical product ad')
    assert b['mode'] == 'development' and b['routes']
    assert breakdown.detail('Y04')['status'] == 'no detailed annotation'
    cov = study_audit.audit()
    assert cov['private_studies']['sampled_ranges'] == 0
    print('PASS graceful behavior without private study index')

def test_init_command():
    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / 'demo-reel'
        res = run('./studio', 'init', str(target))
        assert res.returncode == 0, res.stderr
        for name in ('edit.json', 'brief.md', 'review.md'):
            assert (target / name).is_file(), name
        data = json.loads((target / 'edit.json').read_text())
        assert data['version'] == 2 and data['size'] == [1080, 1920]
    print('PASS ./studio init workspace scaffolding')

def test_doctor_structure():
    res = run('./studio', 'doctor')
    assert res.returncode in (0, 2), res.stderr
    data = json.loads(res.stdout)
    for key in ('status', 'core_ready', 'core_missing', 'packs', 'models_checked'):
        assert key in data, data
    print('PASS ./studio doctor JSON schema')

def test_privacy_and_hygiene():
    bad = re.compile(r'/(?:home|Users)/[a-z0-9_.-]+/|BEGIN (?:RSA |OPENSSH )?PRIVATE KEY', re.I)
    hits = []
    files = run('git', 'ls-files', '--cached', '--others', '--exclude-standard', '-z')
    if files.returncode:
        raise RuntimeError(files.stderr)
    for name in files.stdout.split('\0'):
        p = ROOT / name
        if not p.is_file() or p.name == 'publiccheck.py':
            continue
        if p.suffix.lower() in ('.mp4', '.png', '.jpg', '.wav', '.webp'):
            continue
        txt = p.read_text(errors='ignore')
        if p.suffix == '.md':
            for ref in re.findall(r'\]\(([^)]+)\)', txt):
                if not ref.startswith(('https:', 'http:', '#')):
                    assert (p.parent / ref.split('#')[0]).exists(), (name, ref)
        for m in bad.finditer(txt):
            line = txt[:m.start()].count('\n') + 1
            hits.append(f'{name}:{line}')
    assert not hits, 'Review paths or key headers: ' + ', '.join(hits)
    print('PASS public text path and private key header checks')

if __name__ == '__main__':
    test_cli_help()
    if not Path('library/studies.tsv').exists():
        test_missing_study_index_graceful()
    test_init_command()
    test_doctor_structure()
    test_privacy_and_hygiene()
