"""Train on synthetic-v1 only. Select by strict validation span F1."""
import hashlib
import json
import platform
from collections import Counter, defaultdict
from importlib.metadata import version
from pathlib import Path
from tempfile import TemporaryDirectory

if __package__:
    from .crf import MODEL, features, spans
else:
    from crf import MODEL, features, spans

ROOT = Path(__file__).resolve().parent
DATA = ROOT/'synthetic-v1'


def score(gold,predicted,label=None):
    hits = actual = guesses = exact = 0
    for truth,pred in zip(gold,predicted,strict=True):
        if len(truth)!=len(pred):
            raise ValueError('Token counts differ')
        a,b = spans(truth),spans(pred)
        if label:
            a,b = ({s for s in group if s[0]==label} for group in (a,b))
        actual += len(a)
        guesses += len(b)
        hits += len(a & b)
        exact += a==b
    return dict(hits=hits,gold=actual,predicted=guesses,precision=hits/max(1,guesses),
                recall=hits/max(1,actual),f1=2*hits/max(1,actual+guesses),
                exact_messages=exact,messages=len(gold))


def load(split,manifest):
    data = (DATA/(split+'.jsonl')).read_bytes()
    if hashlib.sha256(data).hexdigest()!=manifest['splits'][split]['sha256']:
        raise ValueError('Corpus checksum mismatch')
    return [json.loads(line) for line in data.splitlines()]


def gold(rows):
    return [[t['tag'] for t in r['tokens']] for r in rows]


def evaluate(rows,tagger,lookup):
    y = gold(rows)
    pred = [tagger.tag(features(r['tokens'])) for r in rows]
    base = [[lookup.get(t['text'].casefold(),'O') for t in r['tokens']] for r in rows]
    labels = sorted({tag[2:] for seq in y for tag in seq if tag!='O'})
    slices = {}
    for family in sorted({r['family'] for r in rows}):
        idx = [i for i,r in enumerate(rows) if r['family']==family]
        slices[family] = score([y[i] for i in idx],[pred[i] for i in idx])
    return dict(crf=score(y,pred),baseline=score(y,base),by_family=slices,
                by_entity={k:score(y,pred,k) for k in labels})


def main():
    import pycrfsuite
    from sklearn_crfsuite import CRF
    manifest = json.loads((DATA/'manifest.json').read_text())
    train,valid = (load(split,manifest) for split in ('train','validation'))
    counts = defaultdict(Counter)
    for row in train:
        for t in row['tokens']:
            counts[t['text'].casefold()][t['tag']] += 1
    lookup = {w:c.most_common(1)[0][0] for w,c in counts.items()}
    x = [features(r['tokens']) for r in train]
    y = gold(train)
    vx = [features(r['tokens']) for r in valid]
    params = dict(algorithm='lbfgs',max_iterations=80,all_possible_transitions=True)
    results = []
    with TemporaryDirectory(dir=ROOT) as folder:
        for c1,c2 in [(0.1,0.1),(0.02,0.05),(0.3,0.2)]:
            path = Path(folder)/str(c1)
            model = CRF(**params,c1=c1,c2=c2,model_filename=str(path))
            model.fit(x,y)
            result = dict(c1=c1,c2=c2,size=path.stat().st_size,
                          validation=score(gold(valid),model.predict(vx)))
            print(result,flush=True)
            results.append(result)
            del model
        best = max(results,key=lambda r:(r['validation']['f1'],-r['size']))
        weights = (Path(folder)/str(best['c1'])).read_bytes()
    tagger = pycrfsuite.Tagger()
    tagger.open_inmemory(weights)
    report = dict(feature_version=1,python=platform.python_version(),corpus=manifest,
                  packages={k:version(k) for k in ('sklearn-crfsuite','python-crfsuite')},
                  params=params,trials=results,selected=best,sha256=hashlib.sha256(weights).hexdigest(),
                  test=evaluate(load('test',manifest),tagger,lookup))
    MODEL.write_bytes(weights)
    (ROOT/'metrics.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print('Test',report['test']['crf'],'Baseline',report['test']['baseline'])


if __name__=='__main__':
    main()
