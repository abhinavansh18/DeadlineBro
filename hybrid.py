"""Local linear-chain CRF decoding and constrained reconciliation with task rules."""
from functools import lru_cache
from hashlib import sha256
from importlib.resources import files
import json
import re

from ml.crf import extract as entities
from model import DATE, TIME, RELATIVE, extract, SUBJECT, TASK

DIGEST = 'a9a199b1455c20679a373059c8b02647dd564ac82a87c362a0be1eb3f6bcd9df'


class Decoder:
    def __init__(self,data):
        self.labels = data['labels']
        self.weights = data['states']
        self.transitions = data['transitions']

    def tag(self,rows):
        # Viterbi: for each label keep the best preceding label and its path score.
        scores = []
        links = []
        for attrs in rows:
            emission = [0.0]*len(self.labels)
            for name,value in attrs.items():
                if not value:
                    continue
                key = name+':'+value if isinstance(value,str) else name
                for label,weight in self.weights.get(key,()):
                    emission[label] += weight
            if scores:
                back = []
                for label,edges in enumerate(self.transitions):
                    candidates = [a+b for a,b in zip(scores,edges)]
                    prev = max(range(len(scores)),key=candidates.__getitem__)
                    back.append(prev)
                    emission[label] += candidates[prev]
                links.append(back)
            scores = emission
        if not scores:
            return []
        path = [max(range(len(scores)),key=scores.__getitem__)]
        for back in reversed(links):
            path.append(back[path[-1]])
        return [self.labels[i] for i in reversed(path)]


@lru_cache(maxsize=1)
def get_model():
    try:
        data = files('ml').joinpath('weights.json').read_bytes().replace(b'\r\n',b'\n')
    except (OSError,KeyError):
        return None
    return Decoder(json.loads(data)) if sha256(data).hexdigest()==DIGEST else None


def status():
    return 'Hybrid (trained CRF + rules)' if get_model() else 'Rules only - CRF missing or invalid'


def predict(text):
    model = get_model()
    return entities(text,model) if model else []


def resolve(text,now,known,academic):
    """Suggest single-event academic fields only. No model-written dates or times."""
    from everyday import manual
    labels = predict(text)
    courses = [v for k,v in labels if k in ('SUBJECT','CODE')]
    activities = [v for k,v in labels if k=='ACTIVITY']
    course = courses[0] if len(courses)==1 else ''
    activity = activities[0] if len(activities)==1 else ''
    if (not re.fullmatch(r'[A-Za-z][A-Za-z& .0-9-]{1,39}',course)
            or not course[0].isupper() or course not in text
            or re.search(DATE+'|'+TIME+'|'+RELATIVE+'|'+TASK,course,re.I)):
        course = ''
    # Keep ordinary personal titles intact unless a course and an academic
    # activity occur together in a submission instruction.
    extra = bool(course and activity and re.search(r'\b(submit|upload|due|deadline)\b',text,re.I)
                 and re.fullmatch(r'worksheet|tutorial|problem set|practical file|assgn|assignmnt',activity,re.I))
    if not academic and not extra:
        return manual(text,now),[]
    if extra and not re.search(SUBJECT,text,re.I) and course not in known:
        known = [*known,course]
    fields = extract(text,now,known)
    filled = []
    if course and (not fields['subject'] or extra and fields['subject']==course):
        fields['subject'] = course
        filled.append('subject')
    if extra and not fields['task']:
        numbers = [v for k,v in labels if k=='NUMBER' and v.isdigit()]
        number = numbers[0] if len(numbers)==1 and re.search(
            re.escape(activity)+r'\s*#?\s*'+numbers[0]+r'\b',text,re.I) else ''
        fields['task'] = (activity+' '+number).strip()
        filled.append('task')
    return fields,filled
