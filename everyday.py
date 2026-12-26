"""Manual entry keeps the student's own words. Only explicit dates and times are removed."""
import re
from datetime import timedelta
from model import ISO_DAY, SHORT_DAY, HOUR, DATE, RELATIVE, TIME, TASK, SUBJECT, parse_clock, parse_day

WHEN = '|'.join((ISO_DAY,DATE,SHORT_DAY,RELATIVE))
FIELDS = {'subject':'subject','task':'task','date':'day','time':'clock'}


def everyday_context(text):
    # Work and personal nouns take precedence over ambiguous words like AI or lab.
    return bool(re.search(
        r'\b(?:client|invoice|proposal|insurance|dentist|clinic|hospital|doctor|'
        r'appointment|rent|bill|passport|subscription|payroll|laptop|internal (?:review|meeting|audit))\b'
        r'|^(?:book|collect|pick up|schedule)\b.*\blab (?:test|results?|reports?)\b',
        text,re.I))


def academic(text, known):
    if re.search(SUBJECT,text,re.I) or re.search(r'\b(?:assignment|quiz|internal|lab|exam|practical)\b',text,re.I):
        return True
    if re.search(TASK,text,re.I):
        return any(re.search(r'\b'+re.escape(s)+r'\b',text,re.I) for s in known)
    return False


def normalize_noon(text):
    return re.sub(r'\b(at|by)\s+(?:noon|midday)\b',r'\1 12 pm',text,flags=re.I)


def manual(text,now):
    text = normalize_noon(text)
    if re.search(r'\bby next week\b',text,re.I):
        raise ValueError('Please clarify the cutoff for "by next week".')
    eod = re.search(r'\b(?:eod|end of (?:the )?day)\b',text,re.I)
    if eod:
        text = re.sub(r'\b(?:by\s+)?(?:eod|end of (?:the )?day)\b',' ',text,flags=re.I)
        if not re.search(WHEN,text,re.I):
            text += ' today'
    dates = list(re.finditer(WHEN,text,re.I))
    clocks = list(re.finditer(TIME,text,re.I))
    hours = list(re.finditer(HOUR,text,re.I))
    if len(dates)>1 or len(clocks)+len(hours)>1:
        raise ValueError('Type one task at a time with add, a title and an optional date and time.')
    period = re.search(r'\b(morning|afternoon|evening|night)\b',text,re.I)
    title = re.sub(HOUR,' ',text,flags=re.I)
    if period and dates and not clocks:
        title = re.sub(r'\b(?:morning|afternoon|evening|night)\b',' ',title,flags=re.I)
    title = re.sub(r'\b(?:on|by|at|before|due)\s+(?=(?:'+WHEN+'|'+TIME+'))',' ',title,flags=re.I)
    title = re.sub(WHEN+'|'+TIME,' ',title,flags=re.I)
    title = re.sub(r'^remind me to\s+','',title.strip(),flags=re.I)
    title = ' '.join(title.split()).strip(' ,.-:')
    if len(title)>160 or not any(ch.isalpha() for ch in title):
        raise ValueError('Please type a short task, e.g. add Pay electricity bill tomorrow at 6 pm.')
    fields = dict(personal=True,subject='',task=title,day='',end='',clock='')
    if period and dates and not clocks:
        fields['period_hint'] = period[0].lower()
    if hours:
        fields['hour_hint'] = str(int(hours[0][1]))
    if dates:
        day = dates[0][0]
        if re.fullmatch(SHORT_DAY,day,re.I):
            fields['year_proposed'] = True
        if day.lower()=='next week':
            start = now.date()+timedelta(days=7-now.weekday())
            fields.update(day=str(start),end=str(start+timedelta(days=6)))
        else:
            fields['day'] = str(parse_day(day,now.date()))
    if eod and not clocks:
        fields['period_hint'] = 'end of day'
    if clocks:
        fields['clock'] = parse_clock(clocks[0][0])
    return fields


ACTION = r'^(?:pay|call|buy|renew|meet|book|send|pick up|get|recharge|remind me|submit|attend|schedule)\b'


def starts_task(text):
    return bool(re.search(ACTION,text,re.I) or
                (re.search(TASK,text,re.I) and re.search(SUBJECT+'|'+WHEN,text,re.I)))


def normalize(text):
    text = normalize_noon(text)
    # In a forward-looking instruction "kal" is a proposed tomorrow, always previewed.
    if re.search(r'\b(?:karna|submit|baje)\b',text,re.I):
        text = re.sub(r'\bkal\b','tomorrow',text,flags=re.I)
    text = re.sub(r'\b(1[0-2]|[1-9])\s+baje\b',r'at \1',text,flags=re.I)
    return text


def guidance(cmd):
    if cmd.startswith('delete ') and not re.fullmatch(r'delete #?[0-9]{1,18}',cmd):
        return 'Nothing deleted. Use delete ID for one task.'
    if re.search(r'\b(?:yesterday|last week)\b',cmd):
        return 'That date has passed. Send a future date instead.'
    if re.search(r'\b(?:every (?:day|week|month|year|monday|weekday)|daily|monthly|weekly|yearly)\b',cmd):
        return 'Repeating reminders are not supported yet. Add one occurrence with an exact date.'
    if re.search(r'\b(?:next|last) (?:mon|tues|wednes|thurs|fri|satur|sun)day\b',cmd):
        return 'Which calendar date do you mean? Please resend with DD/MM/YY.'
    if re.search(r'\bbefore tomorrow\b',cmd):
        return 'Do you mean by tonight or at a time tomorrow? Please resend with a date and time.'
    if cmd.startswith('what happens if i forget'):
        return 'Type pending to review tasks. While running, I check missing details at 6 PM IST and remind you before timed deadlines.'
    if cmd in ('ok','okay','thanks','thank you','no','sure') or cmd.endswith('?'):
        return 'Nothing saved. Type pending to review tasks or help for commands.'
    keyboards = ('qwertyuiop','asdfghjkl','zxcvbnm')
    if len(cmd)>=6 and any(cmd in row or cmd in row[::-1] for row in keyboards):
        return 'Please give me a task, for example Call dentist tomorrow.'


def relative_alarm(text,now):
    match = re.fullmatch(r'remind me in (\d{1,4}) (min(?:ute)?s?|hours?)(?: to (.+))?',text,re.I)
    if not match:
        return None
    minutes = int(match[1])*(60 if match[2].lower().startswith('h') else 1)
    if not 1<=minutes<=10080:
        raise ValueError('Choose a delay from one minute to seven days.')
    when = now+timedelta(minutes=minutes)
    return dict(personal=True,subject='',task=match[3] or 'Reminder',day=str(when.date()),
                end='',clock=when.strftime('%H:%M:%S'),alarm=True)


def shared_day_cards(text,now):
    header = re.match(r'^(today|tomorrow|tmrw|day after tomorrow)\b[ ,]*(?:i have to )?',text,re.I)
    if not header or len(re.findall(TIME,text,re.I))<2:
        return []
    parts = re.split(r',\s*(?:and\s+)?|\s+and\s+',text[header.end():],flags=re.I)
    if not 2<=len(parts)<=8 or any(len(re.findall(TIME,p,re.I))!=1 for p in parts):
        return []
    return [manual(p+' '+header[1],now) for p in parts]
