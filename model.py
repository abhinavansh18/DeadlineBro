import json
import logging
from functools import lru_cache
from pathlib import Path
import re
from collections import Counter
from math import log
from datetime import datetime, timedelta, timezone

IST = timezone(timedelta(hours=5, minutes=30))
SUBJECT = r'\b(?:DBMS|OS|CN|DAA|OOP|DSA|AI|ML|Operating Systems|Computer Networks|Mathematics|Physics|Chemistry|Data Structures|Database Management Systems)\b'
TASK = r'\b(?:assignment|internal(?: assessment)?|quiz|lab(?: record| file)?|exam(?:ination)?|mini project|project|practical|registration|submission|report|presentation)\b(?:\s*[-#:]?\s*\d+\b(?![./-]\d))?'
MONTH = r'(?:jan(?:uary)?|feb(?:ruary)?|mar(?:ch)?|apr(?:il)?|may|jun(?:e)?|jul(?:y)?|aug(?:ust)?|sep(?:tember)?|oct(?:ober)?|nov(?:ember)?|dec(?:ember)?)'
# Require a consistent numeric date shape, so "assignment 2 20/12/26"
# starts its date at 20. Month names can still use whitespace.
DATE = (rf'\b(?=\d{{1,2}}(?:st|nd|rd|th)?(?:[ /.-]+{MONTH}\b|[/.-]\d{{1,2}}[/.-]|\s+\d{{1,2}}\s+\d{{4}}\b))'
        rf'(\d{{1,2}})(?:st|nd|rd|th)?[ /.-]+({MONTH}|\d{{1,2}}),?[ /.-]+(\d{{4}}|\d{{2}})\b')
ISO_DAY = r'\b\d{4}-\d{2}-\d{2}\b'
SHORT_DAY = rf'\b\d{{1,2}}(?:st|nd|rd|th)?\s+{MONTH}\b(?!,?\s+\d{{4}}\b)'
TIME = r'\b(\d{1,2})(?::(\d\d))?\s*(am|pm)\b|\b(\d{1,2}):(\d\d)\b'


def features(text):
    # Mask changing details so the classifier learns wording, not specific dates.
    for pattern, label in [(DATE,'date'), (TIME,'time'), (SUBJECT,'subject'), (TASK,'task')]:
        text = re.sub(pattern, label, text, flags=re.I)
    return re.findall('[a-z]+', text.lower())


def train():
    counts = [Counter(), Counter()]
    for subject in ['DBMS', 'OS', 'CN']:
        for task in ['assignment 1', 'quiz', 'internal 2', 'lab record']:
            for day in ['21 December 2026', '22/12/2026']:
                name = f'{subject} {task}'
                positive = [f'Submit {name} by {day}', f'{name} due on {day}',
                            f'{name} scheduled for {day}', f'{name} deadline is {day}',
                            f'{name} will be held on {day}']
                negative = [f'{name} cancelled on {day}', f'{name} results released on {day}',
                            f'{name} marks announced {day}', f'{name} solutions shared {day}',
                            f'{name} completed on {day}']
                for group, rows in enumerate([negative, positive]):
                    for row in rows:
                        counts[group].update(features(row))
    return counts


def load_model(path=Path(__file__).with_name('intent.json')):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        if (isinstance(data,list) and len(data)==2 and
                all(isinstance(c,dict) and c and all(type(n) is int and 0<n<10**9
                    for n in c.values()) for c in data)):
            return [Counter(c) for c in data]
    except (OSError,ValueError):
        pass
    logging.warning('Intent model unavailable. Using keyword rules.')
    return None




@lru_cache(maxsize=1)
def intent_model():
    return load_model()


def actionable(text):
    model = intent_model()
    if model is None:
        return bool(re.search(r'\b(submit|due|deadline|by|scheduled)\b',text,re.I))
    # Multinomial naive Bayes with equal class priors and add-one smoothing.
    vocabulary = model[0].keys() | model[1].keys()
    words = [w for w in features(text) if w in vocabulary]
    def score(counts):
        return sum(log((counts[w]+1)/(counts.total()+len(vocabulary))) for w in words)
    return score(model[1]) > score(model[0])



WEEKDAYS = 'monday tuesday wednesday thursday friday saturday sunday'.split()
RELATIVE = (r'\b(?:day after tomorrow|today|tomorrow|tmrw|tmr|next week|'
            r'in \d{1,3} days?|\d{1,3} days? from now|(?:this )?(?:'
            + '|'.join(WEEKDAYS) + r'))\b')
HOUR = (r'\b(?:at|by)\s+(0?[1-9]|1[0-2])'
        r'(?=\s*(?:[.!?,]?\s*$|on\b|' + RELATIVE + r'))')


def parse_day(value, today):
    word = value.lower().strip()
    offsets = {'today':0,'tomorrow':1,'tmrw':1,'tmr':1,'day after tomorrow':2}
    if word in offsets:
        return today + timedelta(days=offsets[word])
    weekday = word.removeprefix('this ')
    if weekday in WEEKDAYS:
        return today + timedelta(days=(WEEKDAYS.index(weekday)-today.weekday())%7)
    distance = re.fullmatch(r'(?:in (\d{1,3}) days?|(\d{1,3}) days? from now)',word)
    if distance:
        return today + timedelta(days=int(distance[1] or distance[2]))
    if re.fullmatch(ISO_DAY,word):
        year,month,day = word.split('-')
        value = f'{day}/{month}/{year}'
    if re.fullmatch(SHORT_DAY,word,re.I):
        for year in range(today.year,today.year+5):
            try:
                return parse_day(f'{word} {year}',today)
            except ValueError:
                continue
        raise ValueError('Invalid calendar date.')
    match = re.fullmatch(DATE,value,re.I)
    if not match:
        raise ValueError('Use DD/MM/YY or DD/MM/YYYY, for example 20/12/26.')
    day, month, year = match.groups()
    if len(year)==2:
        year = '20'+year
    if not month.isdigit():
        month = 'jan feb mar apr may jun jul aug sep oct nov dec'.split().index(month[:3].lower())+1
    try:
        result = datetime(int(year),int(month),int(day)).date()
    except ValueError:
        raise ValueError('Invalid calendar date.') from None
    if result < today:
        raise ValueError('This deadline has passed.')
    return result


def parse_clock(value):
    match = re.fullmatch(TIME,value,re.I)
    if not match:
        raise ValueError('Use 5 PM or 17:00.')
    h,m,period,h24,m24 = match.groups()
    hour, minute = int(h or h24), int(m or m24 or 0)
    if period:
        if not 1 <= hour <= 12:
            raise ValueError('Invalid clock time.')
        hour = hour%12 + 12*(period.lower()=='pm')
    if hour>23 or minute>59:
        raise ValueError('Invalid clock time.')
    return f'{hour:02}:{minute:02}'


def extract(text, now, known=()):
    if re.search(r'\b(cancel\w*|postpon\w*|extended|extension|not|marks|results?|solutions?|completed|ignore|rescheduled)\b', text, re.I):
        raise ValueError('Possible update or announcement. Nothing changed. Check pending.')
    if re.search(r'\bby next week\b',text,re.I):
        raise ValueError('Please clarify the cutoff for "by next week" and resend.')
    dates = list(re.finditer(DATE+'|'+RELATIVE,text,re.I))
    times = list(re.finditer(TIME,text,re.I))
    rest = re.sub(DATE+'|'+TIME,' ',text,flags=re.I)
    tasks = re.findall(TASK,rest,re.I)
    pattern = SUBJECT
    if known:
        pattern = r'\b(?:'+'|'.join(map(re.escape,sorted(known,key=len,reverse=True)))+r')\b|'+SUBJECT
    subjects = re.findall(pattern,rest,re.I)
    if any(len(group)>1 for group in (dates,times,tasks,subjects)):
        raise ValueError('Please send one subject, task and deadline at a time.')
    if not (tasks or subjects or dates):
        raise ValueError('Send a task, subject or date.')
    fields = dict(subject=next(iter(subjects),''),task=next(iter(tasks),''),
                  day='',end='',clock=parse_clock(times[0][0]) if times else '')
    hour = re.search(HOUR,text,re.I)
    if hour and not times:
        fields['hour_hint'] = str(int(hour[1]))
    if dates:
        value = dates[0][0]
        if value.lower()=='next week':
            first = now.date()+timedelta(days=7-now.weekday())
            fields.update(day=str(first),end=str(first+timedelta(days=6)))
        else:
            fields['day'] = str(parse_day(value,now.date()))
    return fields
