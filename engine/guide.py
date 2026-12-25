"""Low-context direction and reference lookup. Never open private originals for routing."""
import re, json, math
from pathlib import Path
from collections import Counter
import facets

def terms(s):
    return set(re.findall(r'[a-z0-9]+', s.lower())) - set('a the and for with this that on in from is it of to how an at as or its make video edit my'.split())

def routes(query):
    q = terms(query)
    r = []
    for line, profile in zip(Path('library/routes.tsv').read_text().splitlines(), Path('library/profiles.tsv').read_text().splitlines(), strict=True):
        key, aliases, question, choice, sound, refs, revision = line.split('|')
        score = len(q & terms(aliases + ' ' + key))
        if not score:
            continue
        if key in ('essay', 'music') and score == 1 and not q & {'longform', 'essay', 'chapter', 'concert', 'performance', 'dance', 'musicvideo'}:
            score = .2
        if key == 'short':
            score = min(.75, score)
        r.append((score, dict(route=key, question=question, choice=choice, sound_and_layout=sound, study=refs.split() if refs != '-' else [], revision=revision, check=profile.split('\t')[-1])))
    result = [v for _, v in sorted(r, key=lambda x: -x[0])[:2]]
    missing = {v['route']: v for v in result if not v['study']}
    leads_file = Path('library/genre-leads.tsv')
    if missing and leads_file.is_file():
        for row in leads_file.read_text().splitlines():
            key, name, url, question = row.split('\t')
            if key in missing:
                missing[key]['lead'] = dict(source=name, url=url, inspect=question, status='listing only, verify playback, no reuse rights')
    return result

def cards(query='', limit=3, include_all=False):
    studies_file = Path('library/studies.tsv')
    if not studies_file.is_file():
        return []
    rows = [s.split('\t') for s in studies_file.read_text().splitlines() if s.strip() and not s.startswith('#')]
    if not rows:
        return []
    timing_file = Path('benchmarks/results/study-timing.jsonl')
    timing = {(d['key'], float(d['window'][0])): d for d in map(json.loads, timing_file.read_text().splitlines())} if timing_file.is_file() else {}
    from breakdown import notes
    annotations = notes()
    classifications = facets.catalog()
    q = terms(query)
    counts = Counter(t for row in rows for t in terms(' '.join(row)))
    extra = {}
    transfer_file = Path('library/transfer.tsv')
    if transfer_file.is_file():
        for line in transfer_file.read_text().splitlines():
            k, t, tech, cause, check = line.split('|')
            extra[k, float(t)] = (tech, cause, check)
    hits = []
    for key, span, tags, observation, adapt in rows:
        tech, cause, test = extra.get((key, float(span.split('-')[0])), ('', '', ''))
        a, b = map(float, span.split('-'))
        note = annotations.get(f'{key}@{a:g}')
        if note:
            tags += ' ' + note['tags']
        found = q & terms(' '.join((key, tags, tech, observation, adapt)))
        if not found and not include_all:
            continue
        score = sum(math.log((len(rows) + 2) / (counts[t] + 1)) * (6 if t == key.lower() else 2 if t in terms(tags) else 1) for t in sorted(found))
        ev = timing.get((key, a), {})
        labels = dict(classifications.get(f'{key}@{a:g}', {}), sound=facets.sounds(ev.get('visual_changes_s'), ev.get('audio_rises_s')))
        folder = Path('projects/references') / key
        original = False
        if (folder / 'stats.json').exists():
            from refmedia import available
            original = available(key)
        hits.append((score, dict(
            id=key, tags=tags, facets=labels,
            detail=f'./studio breakdown {key} {a:g}' if note else None,
            playback=f'projects/references/index.html#{key}@{a:g}' if original and Path('projects/references/index.html').is_file() else None,
            range_s=[a, b], techniques=tech, mechanism=cause, review=test, matched=sorted(found),
            observed=observation, try_it=adapt, frame_changes=ev.get('visual_changes_s'), energy_rises=ev.get('audio_rises_s'),
            rights='private study only', original_available=original,
            strip=f'./studio strip {key} {a} {b - a:.2f} 8' if (folder / 'stats.json').exists() else None,
        )))
    return [v for _, v in sorted(hits, key=lambda x: -x[0])[:limit]]

def brief(query):
    if terms(query) & {'replace', 'relink', 'typo', 'correct', 'resize', 'revise', 'trim'}:
        return dict(mode='revision', steps=['Read saved edit and isolate affected shots', 'Save sibling version and run ./studio scope OLD.json NEW.json for review ranges', 'Audit changed facts, sound and joins'])
    selected = routes(query)
    index = Path('library/studies.tsv')
    # IDs in the original route table belonged to a different collection.
    # Match this checkout's notes by their content, never by ID coincidence.
    local = cards(query) if index.exists() else []
    for route in selected:
        route['study'] = [row['id'] for row in local[:1]]
    matches = {'meridian':'watch luxury dial timepiece product automatic', 'drift':'travel landscape sunrise print poster mountains nature', 'helix':'science particles research dna biotech molecule', 'cards':'kinetic explainer typography', 'press':'square type gsap', 'stage':'blender mechanism lighting alpha', 'cut':'timeline cut dialogue edit'}
    scores = [(len(terms(query) & terms(words+' '+name)),name) for name,words in matches.items()]
    score,name = max(scores)
    return dict(
        starter=f'./studio start {name} projects/SLUG' if score else None,
        mode='development' if selected or score else 'no route',
        format_checks=['Test first frame muted, check captions and lower interface crop'] if terms(query) & {'short', 'shorts', 'vertical', 'tiktok', 'reel', 'reels', 'portrait'} else [],
        routes=selected,
        queries=[f'./studio cards {id}' for id in dict.fromkeys(k for r in selected for k in r['study'][:1])],
    )

def semantic_scores(query, rows):
    import numpy as np, tempfile, os
    from enrich import sentence_encoder
    from editor import cache, stamp
    if not Path('models/search/model_quantized.onnx').is_file():
        raise FileNotFoundError('MiniLM is optional')
    embed = sentence_encoder()
    ordered = sorted(rows, key=lambda r: (r['id'], r['range_s'][0]))
    texts = [' '.join((r['tags'], r['observed'], r['try_it'])) for r in ordered]
    target = cache(['study-notes-v1', texts, stamp('models/search/tokenizer.json'), stamp('models/search/model_quantized.onnx'), stamp('engine/enrich.py')], '.npy')
    if not target.is_file():
        matrix = np.vstack([embed(texts[i:i + 8]) for i in range(0, len(rows), 8)])
        with tempfile.NamedTemporaryFile(dir=target.parent, delete=False) as f:
            np.save(f, matrix)
        os.replace(f.name, target)
    by_id = {id(row): score for row, score in zip(ordered, np.load(target) @ embed([query])[0])}
    return np.array([by_id[id(row)] for row in rows])

def explore(query):
    """Rank private notes with optional semantic and visual corroboration."""
    query, filters = facets.split(query)
    q = terms(query)
    empty = dict(results=[], mode='insufficient evidence', next='Use ./studio visual on your own media or ./studio brief for genre guidance')
    if not q and not filters:
        return empty
    rows = cards(query, limit=None, include_all=True)
    if not rows:
        return empty
    if not q:
        hits = [r for r in rows if facets.matches(r, filters)]
        for r in hits[:3]:
            r.update(confidence='catalog label', evidence='filter match, verify the action')
        return dict(results=hits[:3], total=len(hits), mode='catalog filters') if hits else empty
    needed = max(1, math.ceil(len(q) * .5))
    fallback = []
    try:
        sims = semantic_scores(query, rows)
    except (OSError, ValueError, ImportError, RuntimeError) as e:
        fallback.append('semantics ' + type(e).__name__)
        sims = [0] * len(rows)
    visual = {}
    if Path('projects/references').is_dir():
        try:
            from vision import desk_index, text
            frames, embeddings = desk_index()
            if frames:
                scores = embeddings @ text(query)
                for j in scores.argsort()[::-1]:
                    k, span, frame, file = frames[j]
                    key = k, float(span.split('-')[0])
                    if key in visual:
                        continue
                    visual[key] = dict(frame=file, at_s=round(frame / 5 + .1, 2), cosine=round(float(scores[j]), 4), rank=len(visual) + 1)
        except (OSError, ValueError, ImportError, KeyError, RuntimeError) as e:
            fallback.append('images ' + type(e).__name__)
    ranked = []
    best = sorted(sims, reverse=True)
    for i, r in enumerate(rows):
        a, b = r['range_s']
        if not facets.matches(r, filters):
            continue
        pic = visual.get((r['id'], a))
        sem = float(sims[i])
        literal = len(r['matched']) >= needed or r['id'].lower() in q
        corroborated = bool(r['matched'] and pic and pic['rank'] <= 3 and pic['cosine'] >= .28 and sem >= .30)
        distinctive = sem >= .36 and sem == best[0] and (len(best) == 1 or sem - best[1] >= .07)
        if not (literal or corroborated or distinctive):
            continue
        r['semantic_cosine'] = round(sem, 3) if not isinstance(sims, list) else None
        r['confidence'] = 'direct ID' if r['id'].lower() in q else 'corroborated candidate' if corroborated else 'single-source candidate'
        r['evidence'] = 'exact ID' if r['id'].lower() in q else 'words and image' if literal and corroborated else 'text match' if literal else 'semantic and image' if corroborated else 'semantic only'
        if pic and pic['rank'] <= 8:
            r['visual_candidate'] = pic
        score = (3 if r['id'].lower() in q else 0) + (.24 / (1 + i) if literal else 0) + (.24 if distinctive else 0) + sem + (.35 / pic['rank'] if pic else 0)
        ranked.append((score, r))
    if not ranked:
        return dict(empty, fallback=fallback)
    ranked.sort(key=lambda pair: -pair[0])
    return dict(results=[c for _, c in ranked[:3]], mode='combined candidates, verify before use' if visual else 'text only', fallback=fallback)

def decision(query):
    """Return one worked decision with its counterexample and limits."""
    candidates = []
    for line in Path('skills/graphy-edit/references/decisions.tsv').read_text().splitlines():
        if not line.strip():
            continue
        name, tags, example, trap, exception, check = line.split('\t')
        hits = terms(query) & terms(name + ' ' + tags)
        if hits:
            candidates.append(((len(hits), query.strip().lower() == name), dict(topic=name, example=example, trap=trap, exception=exception, check=check)))
    return max(candidates, key=lambda item: item[0])[1] if candidates else {'status': 'no matching example'}

if __name__ == '__main__':
    import sys
    print(json.dumps(decision(' '.join(sys.argv[1:])), indent=2, ensure_ascii=False))
