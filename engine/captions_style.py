"""Compile numbered plain SRT into a delivery-sized, measured ASS track."""
import os, re, math
from pathlib import Path
from PIL import ImageFont
from editor import run
from timeline import derive, write, read

def clock(t):
    h, m, s = re.split(':', t)
    return round((int(h) * 3600 + int(m) * 60 + float(s.replace(',', '.'))) * 100)

def ass_time(t):
    mins, cs = divmod(t, 6000)
    h, m = divmod(mins, 60)
    return f'{h}:{m:02}:{cs // 100:02}.{cs % 100:02}'

def compile_track(root, data):
    width, height = data['size']
    mode = data['caption_style']
    if mode not in ('social', 'interview', 'top'):
        raise ValueError('Choose social, interview or top')
    bold = mode == 'social'
    font_family = os.environ.get('GRAPHY_FONT', 'DejaVu Sans')
    path = run('fc-match', '-f', '%{file}', f'{font_family}:style=' + ('Bold' if bold else 'Book'))
    if not path or not Path(path).is_file():
        raise ValueError(f'Font not found via fontconfig ({font_family}). Set GRAPHY_FONT or install DejaVu Sans.')
    size = round(min(width * (.062 if bold else .05), height * (.078 if bold else .061)))
    if size < 9:
        raise ValueError('Caption canvas is too small')
    font = ImageFont.truetype(path, size)
    margin = round(width * (.115 if width < height else .08))
    bottom = round(height * (.12 if mode == 'top' else .225 if width < height else .10))
    stroke = max(1, round(size * .055))
    usable = width - 2 * margin - 4 * stroke
    colors = ['&H00FFFFFF', '&H0085F7FF', '&H00FFE499', '&H00D6B8FF']
    text = [
        '[Script Info]', 'ScriptType: v4.00+', f'PlayResX: {width}', f'PlayResY: {height}',
        'ScaledBorderAndShadow: yes', 'WrapStyle: 2', '[V4+ Styles]',
        'Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding',
    ]
    for i, color in enumerate(colors):
        text.append(f'Style: S{i},{font_family},{size},{color},&H00FFFFFF,&H00101010,&H60000000,{-1 if bold else 0},0,0,0,100,100,0,0,1,{stroke},1,{8 if mode=="top" else 2},{margin},{margin},{bottom},1')
    text.extend(['[Events]', 'Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text'])
    speakers = {}
    fast = []
    last = 0
    cues = (root / data['subs']).read_text(encoding='utf-8-sig').strip()
    for i, block in enumerate(re.split(r'\n\s*\n', cues), 1):
        lines = block.splitlines()
        if len(lines) < 3 or not lines[0].isdigit():
            raise ValueError(f'Invalid numbered SRT cue {i}')
        match = re.fullmatch(r'(\d+:\d\d:\d\d[.,]\d{3})\s*-->\s*(\d+:\d\d:\d\d[.,]\d{3})', lines[1].strip())
        if not match:
            raise ValueError(f'Invalid SRT timing at cue {i}')
        a, b = map(clock, match.groups())
        if a < last or b <= a:
            raise ValueError(f'Check caption duration or overlap at cue {i}')
        last = b
        line = ' '.join(' '.join(lines[2:]).split())
        if not line or re.search(r'[{}\\]|<[^>]+>', line):
            raise ValueError(f'Use plain text without markup in cue {i}')
        speaker = re.match(r'^([^:]{1,24}):\s+', line)
        style = 0
        if speaker:
            name = speaker[1].casefold()
            style = speakers.setdefault(name, 1 + len(speakers) % 3)
        if len(line) * 100 / (b - a) > 21:
            fast.append(i)
        if font.getlength(line) > usable:
            words = line.split()
            pairs = [(' '.join(words[:j]), ' '.join(words[j:])) for j in range(1, len(words))]
            valid = [p for p in pairs if max(map(font.getlength, p)) <= usable]
            if not valid:
                raise ValueError(f'Cue {i} cannot fit two lines at the selected size. Split the cue.')
            line = r'\N'.join(min(valid, key=lambda p: abs(font.getlength(p[0]) - font.getlength(p[1]))))
        text.append(f'Dialogue: 0,{ass_time(a)},{ass_time(b)},S{style},,0,0,0,,{line}')
    return '\n'.join(text) + '\n', dict(cues=i, speakers=len(speakers), font=path, size=size, reading_speed_review=fast[:15], safe_margin_px=[margin, bottom])

def style(src, out, mode):
    root, data = derive(src, out)
    if not data.get('subs'):
        raise ValueError('Attach a numbered SRT as subs first')
    data['caption_style'] = mode
    _, report = compile_track(root, data)
    write(out, data)
    return report

def sidecar(src, out):
    root, data = read(src)
    if not data.get('caption_style') or not data.get('subs'):
        raise ValueError('Use style on a subtitled edit first')
    text, report = compile_track(root, data)
    with open(out, 'x', encoding='utf-8') as f:
        f.write(text)
    return report
