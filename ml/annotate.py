"""Validate local development annotations and export token tags and event links."""
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent
TOKEN = re.compile(r'\d+(?:[.:/]\d+)+|\w+|[^\w\s]')
LABELS = set('ACTIVITY SUBJECT CODE DATE START END CUTOFF VENUE BATCH NUMBER'.split())
ROLES = set('session deadline alternative change task context'.split())


def tokenize(text):
    line = 1
    previous = 0
    for match in TOKEN.finditer(text):
        line += text.count('\n', previous, match.start())
        yield dict(text=match[0], start=match.start(), end=match.end(), line=line)
        previous = match.end()


def convert(text, spec):
    tokens = [dict(token, tag='O') for token in tokenize(text)]
    cursor = 0
    spans = spec['spans']
    previous = 0
    for idx,(label,start,end) in enumerate(spans):
        if label not in LABELS or not previous <= start < end <= len(text):
            raise ValueError(f'Bad span {idx}')
        # Valid spans are ordered and disjoint, so a token is visited at most once.
        while cursor < len(tokens) and tokens[cursor]['start'] < start:
            cursor += 1
        first = cursor
        while cursor < len(tokens) and tokens[cursor]['end'] <= end:
            cursor += 1
        inside = tokens[first:cursor]
        if not inside or inside[0]['start']!=start or inside[-1]['end']!=end:
            raise ValueError(f'Span {idx} cuts a token')
        for pos,tok in enumerate(inside):
            tok['tag'] = ('I-' if pos else 'B-')+label
            tok['span'] = idx
        previous = end
    used = set()
    for role,*refs in spec['events']:
        if role not in ROLES or not refs or len(refs)!=len(set(refs)):
            raise ValueError('Invalid event')
        if any(type(n) is not int or not 0<=n<len(spans) for n in refs):
            raise ValueError('Invalid event reference')
        kinds = Counter(spans[n][0] for n in refs)
        if not kinds['ACTIVITY'] or any(kinds[k]>1 for k in ('START','END','BATCH','CUTOFF','NUMBER')):
            raise ValueError('Ambiguous event')
        used.update(refs)
    if not used or len(used)!=len(spans):
        raise ValueError('Missing event links')
    return tokens


def export():
    cases = json.loads((ROOT.parent/'campus.local.json').read_text(encoding='utf-8-sig'))
    specs = json.loads((ROOT/'labels.local.json').read_text(encoding='utf-8-sig'))
    if [r['id'] for r in cases]!=[s['id'] for s in specs] or len({r['id'] for r in cases})!=len(cases):
        raise ValueError('Case IDs mismatch')
    rows = []
    for case,spec in zip(cases,specs):
        text = case['text']
        digest = hashlib.sha256(text.encode()).hexdigest()
        if digest != spec['sha256']:
            raise ValueError(f"Recheck source offsets for case {case['id']}")
        rows.append(dict(spec,version=1,split='development',tokens=convert(text,spec)))
    output = ROOT/'tokens.local.jsonl'
    output.write_text(''.join(json.dumps(row)+'\n' for row in rows),encoding='utf-8')
    print('Messages',len(rows),'Tokens',sum(len(r['tokens']) for r in rows))
    print('Spans',sum(len(r['spans']) for r in rows),Counter(s[0] for r in rows for s in r['spans']))
    print('Links',sum(len(r['events']) for r in rows),Counter(e[0] for r in rows for e in r['events']))


if __name__ == '__main__':
    export()
