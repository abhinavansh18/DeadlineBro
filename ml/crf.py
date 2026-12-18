"""Feature schema v1. Only raw text and line boundaries are visible at prediction."""
import re
from pathlib import Path
if __package__:
    from .annotate import TOKEN
else:
    from annotate import TOKEN

MODEL = Path(__file__).with_name('deadline-v1.crfsuite')


def tokens(text):
    return [dict(text=m[0],start=m.start(),end=m.end(),
                 line=text.count('\n',0,m.start())+1) for m in TOKEN.finditer(text)]


def features(row):
    words = [t['text'] for t in row]
    shapes = [re.sub('[a-z]', 'x', re.sub('[A-Z]', 'X', re.sub('[0-9]', '0', w)))
              for w in words]
    result = []
    for i,w in enumerate(words):
        attrs = {'bias':1.0, 'upper':w.isupper(), 'number':w.isdigit(),
                 'initial': i==0 or row[i]['line']!=row[i-1]['line'],
                 'last':i==len(row)-1 or row[i]['line']!=row[i+1]['line']}
        for j in range(max(i-2,0),min(i+3,len(row))):
            attrs[f'{j-i}:word'] = words[j].casefold()
            attrs[f'{j-i}:shape'] = shapes[j]
        result.append(attrs)
    return result


def spans(tags):
    found = set()
    i = 0
    while i<len(tags):
        if tags[i]=='O':
            i += 1
            continue
        kind = tags[i][2:]
        start = i
        i += 1
        while i<len(tags) and tags[i]=='I-'+kind:
            i += 1
        # Count orphan continuations as false positives in evaluation.
        found.add((kind if tags[start].startswith('B-') else 'INVALID',start,i))
    return found


def extract(text,tagger):
    if not text.strip() or len(text)>4096:
        raise ValueError('Use 1 to 4096 characters.')
    row = tokens(text)
    tags = tagger.tag(features(row))
    if len(tags)!=len(row):
        raise ValueError('Invalid prediction length')
    return [(kind,text[row[a]['start']:row[b-1]['end']])
            for kind,a,b in sorted(spans(tags),key=lambda item:item[1]) if kind!='INVALID']


if __name__=='__main__':
    import sys
    import pycrfsuite
    tagger = pycrfsuite.Tagger()
    tagger.open(str(MODEL))
    print(extract(' '.join(sys.argv[1:]),tagger))
