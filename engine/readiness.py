"""Local-only inventory. Never install packages or retrieve assets from this command."""
import argparse, ctypes, ctypes.util, hashlib, importlib.metadata as meta, json, os, shutil, subprocess, sys
from pathlib import Path

def pins():
    for line in Path('research/model-files.tsv').read_text().splitlines():
        if not line.strip():
            continue
        digest, path, _ = line.split('\t')
        yield Path(path.replace('cache/models/', 'models/').replace('cache/hyperframes/tts/', 'models/')), digest
    digest, path = Path('research/ocr.sha256').read_text().split()
    yield Path(path), digest

def run(command):
    try:
        p = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, timeout=10)
        return p.stdout.strip() if p.returncode == 0 else ''
    except (OSError, subprocess.TimeoutExpired):
        return ''

def find_browser():
    for cand in (os.environ.get('GRAPHY_BROWSER'), os.environ.get('CHROME_PATH')):
        if cand and Path(cand).is_file():
            return cand
    for name in ('chromium', 'chromium-browser', 'google-chrome', 'google-chrome-stable'):
        found = shutil.which(name)
        if found:
            return found
    for mac_app in (
        '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome',
        '/Applications/Chromium.app/Contents/MacOS/Chromium',
    ):
        if Path(mac_app).is_file():
            return mac_app
    return None

def load_tesseract():
    candidates = [c for c in (
        ctypes.util.find_library('tesseract'),
        'libtesseract.so.5',
        'libtesseract.so',
        'libtesseract.dylib',
        '/opt/homebrew/lib/libtesseract.dylib',
        '/usr/local/lib/libtesseract.dylib',
    ) if c]
    for lib in candidates:
        try:
            ctypes.CDLL(lib)
            return lib
        except OSError:
            continue
    return None

def inventory(deep=False):
    core = []
    optional = []
    mismatch = []

    if not Path('.venv/bin/python').is_file():
        core.append('project Python (.venv) missing')
    for name in ('ffmpeg', 'ffprobe'):
        if not run([name, '-version']):
            core.append(name)
    if 'ffmpeg' not in core:
        if 'libx264' not in run(['ffmpeg', '-hide_banner', '-encoders']):
            core.append('FFmpeg libx264')
        filters = run(['ffmpeg', '-hide_banner', '-filters'])
        for feature in ('subtitles', 'drawtext'):
            if not any(len(row.split()) > 1 and row.split()[1] == feature for row in filters.splitlines()):
                optional.append('FFmpeg ' + feature)

    if not run(['node', '--version']):
        core.append('node')
    for name in ('remotion', 'hyperframes'):
        if not Path('node_modules/.bin', name).is_file():
            core.append('npm package ' + name)

    browser = find_browser()
    if not browser:
        optional.append('chromium or google-chrome')
    if not shutil.which('blender'):
        optional.append('blender (optional for 3D stage)')
    if not load_tesseract():
        optional.append('libtesseract (optional for OCR)')

    font_name = os.environ.get('GRAPHY_FONT', 'DejaVu Sans')
    family = run(['fc-match', '-f', '%{family}', font_name])
    if font_name.lower() not in family.lower():
        optional.append(f'{font_name} or fontconfig')

    if Path('.venv/bin/python').is_file():
        for line in Path('requirements.lock').read_text().splitlines():
            if not line.strip():
                continue
            name, pin = line.split('==')
            try:
                actual = meta.version(name)
            except meta.PackageNotFoundError:
                actual = None
            if actual != pin:
                mismatch.append(name)

    for name, pin in json.loads(Path('package.json').read_text())['dependencies'].items():
        try:
            actual = json.loads(Path('node_modules', name, 'package.json').read_text())['version']
        except (KeyError, ValueError, OSError):
            actual = None
        if actual != pin:
            mismatch.append(name)

    assets = {}
    pinned = list(pins())
    for path, pin in pinned:
        if not path.is_file() or not path.stat().st_size:
            assets[str(path)] = 'not installed'
        elif deep:
            with path.open('rb') as stream:
                if hashlib.file_digest(stream, 'sha256').hexdigest() != pin:
                    assets[str(path)] = 'checksum mismatch'

    packs = {
        'ai_models': 'installed' if all(str(p) not in assets for p, _ in pinned) else 'not installed (run ./setup --with-ai)',
        'sfx_packs': 'installed' if Path('models/sfx/index.json').is_file() and Path('models/field/index.json').is_file() else 'not installed (run ./setup --with-sfx)',
        'opus_motion': 'installed' if Path('library/opus/cli/mgl.mjs').is_file() else 'not installed (run ./setup --with-libs)',
        'shotcraft': 'installed' if Path('library/shotcraft/references').is_dir() else 'not installed (run ./setup --with-libs)',
    }

    if deep:
        if 'libtesseract (optional for OCR)' not in optional and 'models/ocr/eng.traineddata' not in assets:
            if not run([sys.executable, '-c', 'import sys; sys.path.insert(0, "engine"); from perception import OCR; r=OCR(); r.close(); print("ok")']):
                optional.append('English OCR initialization')
        if Path('.venv/bin/python').is_file():
            for name in ('numpy', 'scipy', 'PIL', 'cv2', 'librosa', 'faster_whisper', 'kokoro_onnx', 'scenedetect', 'onnxruntime', 'opentimelineio'):
                if not run([sys.executable, '-c', f'import {name}; print("ok")']):
                    core.append('import ' + name)
        if browser and not run([browser, '--version']):
            optional.append('browser version probe')

    core_blocked = bool(core or mismatch)
    has_gaps = bool(optional or assets or any(v != "installed" for v in packs.values()))
    status = 'blocked' if core_blocked else ('limited' if has_gaps else 'ready')
    return dict(
        status=status,
        core_ready=not core_blocked,
        core_missing=core,
        package_mismatches=mismatch,
        optional_missing=optional,
        packs=packs,
        model_issues=assets,
        models_checked=len(pinned),
        browser=browser,
        check='hashes and import probes' if deep else 'presence and package metadata',
        available_gib=round(shutil.disk_usage('.').free / 2**30, 2),
    )

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--deep', action='store_true')
    parser.add_argument('--strict', action='store_true')
    args = parser.parse_args()
    try:
        result = inventory(args.deep)
    except (OSError, ValueError, KeyError) as exc:
        print(json.dumps(dict(status='blocked', problem=str(exc), next='Run ./setup or check README.md.')))
        sys.exit(2)
    if result['core_missing'] or result['package_mismatches']:
        result['next'] = 'Run ./setup --core (or ./setup --all) to install missing core dependencies.'
    elif result['status'] != 'ready':
        result['next'] = 'Core editing is ready. Optional packs can be added via ./setup --with-ai / --with-sfx / --with-libs.'
    print(json.dumps(result, indent=2))
    sys.exit(2 if (result['core_missing'] or result['package_mismatches']) else int(args.strict and result['status'] != 'ready'))
