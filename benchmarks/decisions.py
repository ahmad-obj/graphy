from guide import decision
from pathlib import Path
rows=Path('skills/graphy-edit/references/decisions.tsv').read_text().splitlines()
assert len(rows)==len({r.split('\t')[0] for r in rows})==20
for row in rows:
    key=row.split('\t')[0]
    example=decision(key)
    assert example['topic']==key and all(len(example[k])>=25 for k in ('example','trap','exception','check'))
    assert len(str(example))<750
for q,key in [('brush metal','material'),('dialogue scope','dialogue'),('timing a punchline','comedy'),('portrait legibility','hierarchy'),('beginner tutorial','context')]:
    assert decision(q)['topic']==key
assert 'topic' not in decision('coral reef')
print('PASS 20 examples and limits, bounded output, five topic queries, unknown topic')
