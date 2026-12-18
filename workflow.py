from datetime import date, datetime, timedelta
from dataclasses import dataclass
import re
from everyday import WHEN
from model import SHORT_DAY, IST, parse_clock, parse_day, SUBJECT, TASK, DATE, RELATIVE, TIME


def missing(f):
    return [name for name in ('subject','task','day','clock')
            if not (name=='subject' and f.get('personal'))
            and (not f[name] or (name=='day' and f['end']))]


def due_at(f):
    if not f['day'] or f['end'] or f['clock'] in ('','none'):
        return None
    return datetime.fromisoformat(f["day"]+'T'+f["clock"]).replace(tzinfo=IST)


def pretty(day):
    return date.fromisoformat(day).strftime('%d %b %Y')


def summary(f):
    title = (f['subject'] or '[subject?]')+' '+(f['task'] or '[task?]')
    if f.get('personal') and not f['subject']:
        title = f['task']
    when = pretty(f['day']) if f['day'] else 'date pending'
    if f['end']:
        when += ' - '+pretty(f['end'])
    clock = {'':'time pending, no alerts','none':'no fixed time, no alerts'}.get(f['clock'],f['clock']+' IST')
    if f.get('hour_hint') and not f['clock']:
        clock = f"{f['hour_hint']} AM or PM pending, no alerts"
    if f.get('period_hint') and not f['clock']:
        clock = f"{f['period_hint']}, exact time pending"
    return f'{title} | {when} | {clock}'


@dataclass
class Draft:
    fields: dict
    stamp: datetime
    questions: list
    subjects: list
    key: int = 0
    uncertain: bool = False

    def edit(self, field):
        self.questions = [field]+[q for q in self.questions if q!=field]
        return self.prompt()

    def options(self):
        hour = self.fields.get('hour_hint')
        if self.questions[0]=='clock' and hour:
            return [hour+' AM',hour+' PM','No fixed time','Later']
        return {'subject':self.subjects[:5], 'task':[] if self.fields.get('personal') else ['Assignment','Quiz','Internal'],
                'day':['Today','Tomorrow'], 'clock':['No fixed time']}[self.questions[0]]+['Later']

    def set_day(self, text, now):
        candidate = dict(self.fields,day=str(parse_day(text,now.date())),end='')
        due = due_at(candidate)
        if due and due<=now:
            raise ValueError('Please enter a future deadline.')
        self.fields = candidate
        if 'day' in self.questions:
            self.questions.remove('day')
        return self.prompt()

    def prompt(self):
        preview = summary(self.fields)
        if self.fields['end']:
            preview += ' (or type date DD/MM/YYYY)'
        if not self.questions:
            prefix = 'Uncertain intent. Review carefully' if self.uncertain else 'Review'
            return f'{prefix}: {preview}. Reply yes, edit a field (e.g. edit time), or cancel.'
        label = {'subject':'subject','task':'task','day':'date (DD/MM/YY or DD/MM/YYYY)','clock':'time (5 PM or 17:00)'}
        if self.questions[0]=='clock' and self.fields.get('hour_hint'):
            hour = self.fields['hour_hint']
            return (f'{preview}\nDid you mean [1] {hour} AM or [2] {hour} PM? '
                    'Reply AM, PM, a different time, or save to decide later.')
        choices = ' | '.join(f'{i} {v}' for i,v in enumerate(self.options(),1))
        return f'{preview}\nWhich {label[self.questions[0]]}? Type an answer or choose: {choices}. Type save to confirm now with missing details.'

    def answer(self, text, now):
        field = self.questions[0]
        options = self.options()
        proposed = False
        if re.fullmatch('[0-9]+',text):
            if len(text)>2 or not 1<=int(text)<=len(options):
                raise ValueError('Choose a listed number.')
            text = options[int(text)-1]
        if text.lower()!='later':
            candidate = self.fields.copy()
            if field=='day':
                reply = re.fullmatch(r'(?P<day>'+WHEN+r')\s+(?:at\s+)?(?P<clock>'+TIME+r')',text,re.I)
                if reply:
                    candidate['clock'] = parse_clock(reply['clock'])
                    candidate.pop('hour_hint',None)
                    candidate.pop('period_hint',None)
                    text = reply['day']
                candidate.update(day=str(parse_day(text,now.date())),end='')
            elif field=='clock':
                dates = list(re.finditer(WHEN,text,re.I))
                if dates and (len(dates)>1 or str(parse_day(dates[0][0],now.date()))!=candidate['day']):
                    raise ValueError('That date differs from the preview. Use edit date first.')
                if text.lower()=='no fixed time':
                    candidate[field] = 'none'
                elif text.lower() in ('am','pm') and candidate.get('hour_hint'):
                    candidate[field] = parse_clock(candidate['hour_hint']+' '+text)
                else:
                    matches = list(re.finditer(TIME,text,re.I))
                    if len(matches)!=1 or re.search(r"\b(?:not|or|don't|except)\b",text,re.I):
                        raise ValueError('Please give one time, like 6 PM or 18:00.')
                    candidate[field] = parse_clock(matches[0][0])
                candidate.pop('hour_hint',None)
                candidate.pop('period_hint',None)
            elif field=='task':
                if len(text)>160 or not any(c.isalpha() for c in text):
                    raise ValueError('Type a short task name.')
                candidate[field] = ' '.join(text.split())
            else:
                if not re.fullmatch(r'[\w][\w .&+/-]{0,59}',text) or not any(c.isalpha() for c in text):
                    raise ValueError('Use a short name.')
                if field=='subject' and len(re.findall(SUBJECT,text,re.I))>1:
                    raise ValueError('Choose one subject.')
                if field=='subject' and re.search(TASK+'|'+DATE+'|'+RELATIVE+'|'+TIME,text,re.I):
                    raise ValueError('Please enter just the subject.')
                candidate[field] = ' '.join(text.split())
            due = due_at(candidate)
            if due and due<=now:
                if field=='clock':
                    candidate['day'] = ''
                    self.fields = candidate
                    self.questions = ['day']+[q for q in self.questions[1:] if q!='day']
                    return 'That time has passed. Pick another date, or use edit time. '+self.prompt()
                raise ValueError('Please enter a future deadline.')
            self.fields = candidate
            proposed = field=='day' and re.fullmatch(SHORT_DAY,text,re.I)
            if field=='day' and candidate['clock'] and 'clock' in self.questions:
                self.questions.remove('clock')
        self.questions.pop(0)
        return ('Please check the proposed year. ' if proposed else '')+self.prompt()
