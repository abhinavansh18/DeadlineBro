"""Reproducible synthetic DeadlineOS corpus. Uses no campus files."""
import hashlib
import json
import random
import re
from collections import Counter
from datetime import date, timedelta
from pathlib import Path

if __package__:
    from .annotate import convert
    from .frames import FRAMES, LINKS
else:
    from annotate import convert
    from frames import FRAMES, LINKS

SEED = 18122026
SPLITS = {'train': (160, (0,1,2)), 'validation': (20,(3,)), 'test': (20,(4,))}
KINDS = dict(c='SUBJECT', a='ACTIVITY', l='ACTIVITY', q='ACTIVITY', r='ACTIVITY',
             f='ACTIVITY', b='BATCH', s='START', e='END', n='NUMBER',
             d='DATE', t='CUTOFF', v='VENUE')
COURSES = ['Analog Electronics','Network Theory','Chemistry','Digital Systems',
           'Signals and Systems','Engineering Maths','DSA','DBMS','COA','DSP',
           'Computer Networks','Microprocessors','OS','OOP','Control Systems']
TASKS = ['Assignment','lab record','worksheet','tutorial','report','problem set',
         'mini project','assgn','assignmnt','practical file']


def calendar(day,style):
    month = 'Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec'.split()[day.month-1]
    return [day.strftime('%d/%m/%Y'), f'{day.day} {month} {day.year}',
            f'{day.day:02}-{month}-{day.year}',day.strftime('%d.%m.%Y')][style]


def clock(minutes,style):
    hour,minute = divmod(minutes,60)
    suffix = 'am' if hour<12 else 'pm'
    return [f'{hour:02}:{minute:02}',f'{hour%12 or 12}:{minute:02} {suffix}',
            f'{hour%12 or 12}.{minute:02}{suffix}'][style]


def sample(rng, family):
    pick = rng.choice
    day = date(2027,1,1)+timedelta(days=rng.randrange(360))
    style = rng.randrange(4)
    n = rng.randint(1,7)
    code = rng.random()<0.32
    subject = (pick(['ECE','MAT','CSE','PHY','EEE'])+str(rng.randint(101,599))
               if code else pick(COURSES))
    values = dict(c=subject, n=str(n), n2=str(n+1),
                  a=pick(TASKS) if family!='alternative' else pick(['viva','finalization','record check']),
                  l=pick(['practice lab','IPCC lab','lab practice','revision session']),
                  q=pick(['lab test','internal assessment','practical exam','lab IA']),
                  v=pick(['Seminar Hall','Room '+str(rng.randint(101,499)),'Lab '+str(n),'Block C']),
                  f=pick(['Robotics workshop','Code sprint','Design challenge','Tech Fest']),
                  r=pick(['registration','team registration','online registration']),
                  d=calendar(day,style),d2=calendar(day+timedelta(days=rng.randint(1,13)),style),
                  t=pick(['EOD','noon','5 pm','17:30','11:59 PM','4.30pm']))
    if family in ('deadline','session','mixed','paired') and rng.random()<0.45:
        values['d'] = pick(['today','tomorrow','next Monday','Friday','next week'])
    if family=='incomplete':
        values['d'] = pick(['next week','Friday',f'{day.day} {calendar(day,1).split()[1]}'])
    batches = rng.sample(['A1','A2','A3','B1','B2'],2)
    style = rng.randrange(3)
    start = pick([480,510,540])
    for i,offset in enumerate([0,90,300,390]):
        suffix = str(i+1) if i else ''
        values['b'+suffix] = batches[i%2]
        values['s'+suffix] = clock(start+offset,style)
        values['e'+suffix] = clock(start+offset+90,style)
    if family=='alternative':
        values['s2'] = values['s3']
    return values,code


def render(rng, family, index):
    values,code = sample(rng,family)
    frame = FRAMES[family][index]
    if family=='schedule':
        line = ['{b} batch {s} to {e}','Batch {b}: {s} - {e}',
                '{b} | {s} till {e}','{b} students: {s} to {e}',
                '{b} ({s} - {e})'][index]
        lines = [re.sub(r'([bse])}',r'\g<1>'+suffix+'}',line) for suffix in ('','2','3','4')]
        frame = frame.replace('{slots}','\n'.join(lines[:2])).replace('{tests}','\n'.join(lines[2:]))
    text = rng.choice(['','','Dear students, ','Reminder: ','Class update\n','Pls note - '])
    spans,ids = [],{}
    pos = 0
    for match in re.finditer(r'\{(\w+)\}',frame):
        text += frame[pos:match.start()]
        key = match[1]
        kind = 'CODE' if key=='c' and code else KINDS[key[0]]
        ids[key] = len(spans)
        spans.append([kind,len(text),len(text)+len(values[key])])
        text += values[key]
        pos = match.end()
    text += frame[pos:]
    events = []
    for link in LINKS[family]:
        role,*keys = link.split()
        if family=='incomplete':
            keys = [k for k in keys if k in ids]
            if 'd' not in ids:
                role = 'task'
        events.append([role]+[ids[k] for k in keys])
    return dict(text=text,spans=spans,events=events)


def generate(seed=SEED):
    seen = set()
    for split,(count,indices) in SPLITS.items():
        rng = random.Random(f'{seed}-{split}')
        rows = []
        for family in FRAMES:
            for i in range(count):
                index = indices[i%len(indices)]
                for _ in range(100):
                    row = render(rng,family,index)
                    normalized = re.sub(r'[\W_]+',' ',row['text'].lower()).strip()
                    if normalized not in seen:
                        seen.add(normalized)
                        break
                else:
                    raise RuntimeError('Exhausted unique examples for '+family)
                row.update(version=1,source='synthetic',split=split,family=family,
                           template=f'{family}-{index}',id=f'syn-{split}-{family}-{i:03}',
                           tokens=convert(row['text'],row))
                rows.append(row)
        rng.shuffle(rows)
        yield from rows


def export():
    output = Path(__file__).parent/'synthetic-v1'
    output.mkdir(exist_ok=True)
    rows = list(generate())
    manifest = dict(version=1,seed=SEED,splits={})
    for split in SPLITS:
        subset = [row for row in rows if row['split']==split]
        data = ''.join(json.dumps(r,separators=(',',':'))+'\n' for r in subset).encode()
        (output/(split+'.jsonl')).write_bytes(data)
        manifest['splits'][split] = dict(messages=len(subset),sha256=hashlib.sha256(data).hexdigest(),
            tokens=sum(len(r['tokens']) for r in subset),
            entities=Counter(s[0] for r in subset for s in r['spans']),
            roles=Counter(e[0] for r in subset for e in r['events']))
    (output/'manifest.json').write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    print('Generated',len(rows),'messages in',output)


if __name__ == '__main__':
    export()
