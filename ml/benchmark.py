"""Run with the training venv. No dependency on sklearn during inference."""
import hashlib
import json
from time import perf_counter
import pycrfsuite
from crf import extract, MODEL, features
from train_crf import evaluate, ROOT, load


def main():
    report = json.loads((ROOT/'metrics.json').read_text())
    assert hashlib.sha256(MODEL.read_bytes()).hexdigest()==report['sha256']
    start = perf_counter()
    tagger = pycrfsuite.Tagger()
    tagger.open(str(MODEL))
    load_ms = 1000*(perf_counter()-start)
    rows = load('test',report['corpus'])
    texts = [r['text'] for r in rows]
    for text in texts:
        extract(text,tagger)
    samples = []
    for text in texts*5:
        start = perf_counter()
        extract(text,tagger)
        samples.append(1000*(perf_counter()-start))
    samples.sort()
    stats = dict(load_ms=load_ms,p50_ms=samples[499],p95_ms=samples[949],
                 max_chars=max(map(len,texts)),samples=len(samples),sha256=report['sha256'])
    print(stats)
    (ROOT/'benchmark.json').write_text(json.dumps(stats,indent=2)+'\n')
    path = ROOT/'tokens.local.jsonl'
    if path.exists():
        from train_crf import score,gold
        real = [json.loads(line) for line in path.read_text().splitlines()]
        y = gold(real)
        pred = [tagger.tag(features(r['tokens'])) for r in real]
        diagnostic = dict(crf=score(y,pred),by_entity={label:score(y,pred,label)
            for label in sorted({t[2:] for seq in y for t in seq if t!='O'})})
        (ROOT/'campus-metrics.local.json').write_text(json.dumps(diagnostic,indent=2)+'\n')
        print('Development only',diagnostic['crf'])


if __name__=='__main__':
    main()
