"""Export CRFsuite's learned parameters for offline, standard-library inference."""
import hashlib
import json
from pathlib import Path

import pycrfsuite

ROOT = Path(__file__).resolve().parent


def export():
    raw = (ROOT/'deadline-v1.crfsuite').read_bytes()
    digest = hashlib.sha256(raw).hexdigest()
    if digest != json.loads((ROOT/'metrics.json').read_text())['sha256']:
        raise ValueError('Native model differs from evaluated checkpoint')
    tagger = pycrfsuite.Tagger()
    tagger.open_inmemory(raw)
    info = tagger.info()
    labels = tagger.labels()
    states = {}
    for (feature,label),weight in info.state_features.items():
        states.setdefault(feature,[]).append([labels.index(label),weight])
    transitions = [[info.transitions.get((prev,label),0) for prev in labels] for label in labels]
    data = dict(version=1,source=digest,labels=labels,states=states,transitions=transitions)
    encoded = (json.dumps(data,sort_keys=True,separators=(',',':'))+'\n').encode()
    (ROOT/'weights.json').write_bytes(encoded)
    print(hashlib.sha256(encoded).hexdigest())


if __name__=='__main__':
    export()
