"""Narrow, review-only extraction for lab notices and IA submissions."""
import re

from model import MONTH, DATE, TIME, parse_clock, parse_day

BATCH = r'\bA[1-9]\d?\s+batch\b'
SLOT = r'\b(\d{1,2}(?:[.:]\d\d)?)\s*(am|pm)?\s*(?:-|to)\s*(\d{1,2}(?:[.:]\d\d)?)\s*(am|pm)?\b'


def card(subject,task,day='',clock=''):
    return dict(subject=subject,task=task,day=day,clock=clock,end='')


def date_hint(text,now):
    match = re.search(DATE+r'|\b(?:today|tomorrow)\b',text,re.I)
    return str(parse_day(match[0],now.date())) if match else ''


def submissions(text,now):
    match = re.search(r'\bassignment\s*(\d+)(?:\s*(?:&|and)\s*(\d+))?',text,re.I)
    if not match or not re.search(r'\b(submit\w*|finaliz\w*)\b',text,re.I):
        return []
    course = re.search(r'\b(?:DSDV|BEC\d{3}|DBMS|OS|CN)\b',text,re.I)
    partial = re.search(r'\b\d{1,2}(?:st|nd|rd|th)?\s+'+MONTH+r'\b',text,re.I)
    day = date_hint(text,now)
    hint = f' (verify {partial[0]} year)' if partial and not day else ''
    return [card(course[0] if course else '', 'Assignment '+n+hint,day)
            for n in match.groups() if n]


def lab_card(text,batch,now):
    matches = list(re.finditer(BATCH,text,re.I))
    header = text[:matches[0].start()]
    sections = {}
    for i,m in enumerate(matches):
        group = m[0].split()[0].upper()
        if group in sections or re.search(r'\b\d{1,2}/\d{1,2}/\d{2}\b',text):
            raise ValueError('Multiple sessions or short year. Verify the date and send each session separately.')
        stop = matches[i+1].start() if i+1<len(matches) else len(text)
        sections[group] = text[m.end():stop]
    if batch not in sections:
        raise ValueError(f"Notice for {', '.join(sections)}, not {batch}. Use batch A2 to change your batch.")
    selected = header+' '+sections[batch]
    course = re.search(r'\b(?:BEC\d{3}|DSDV|Analog(?:\s*&\s*Digital)?|Multisim)\b',selected,re.I)
    kind = re.search(r'\b(?:practice\s+)?lab(?:\s+(?:internals?|IA|test|practice))?\b',selected,re.I)
    label = batch+' '+(kind[0] if kind else 'lab')
    day = date_hint(selected,now)
    weekday = re.search(r'\b(?:Monday|Tuesday|Wednesday|Thursday|Friday|Saturday|Sunday)\b',selected,re.I)
    if weekday and not day:
        label += ' ('+weekday[0]+', confirm date)'
    slot = re.search(SLOT,selected,re.I)
    clock = ''
    if slot:
        start,am,end,pm = slot.groups()
        label += ' '+slot[0].strip()
        if am or pm:
            # For 11-1pm the start is before noon. Always preview the inference.
            suffix = am or pm
            if not am and int(re.split('[.:]',start)[0])%12 > int(re.split('[.:]',end)[0])%12:
                suffix = 'am' if pm.lower()=='pm' else 'pm'
            clock = parse_clock(start.replace('.',':')+suffix)
    else:
        when = re.search(r'\b\d{1,2}[.:]\d\d\b',selected)
        if when:
            label += ' '+when[0]+' (verify AM/PM)'
    room = re.search(r'\b(?:in|room)\s+(\d{3})\b',selected,re.I)
    if room:
        label += ' room '+room[1]
    return card(course[0] if course else '',label,day,clock)


def campus_cards(text,batch,now):
    if re.search(r'\b(?:cancel\w*|postpon\w*|do not|results?|extended)\b',text,re.I):
        return []
    if re.search(BATCH,text,re.I) and re.search(r'\blab\b',text,re.I):
        parts = re.split(r'(?=\bfinalize\b)',text,maxsplit=1,flags=re.I)
        cards = [lab_card(parts[0],batch,now)]
        if len(parts)>1:
            cards.extend(submissions(parts[1],now))
        return cards
    if re.search(r'\bmarks\b',text,re.I) and re.search(r'\bIA\b',text,re.I):
        return submissions(text,now)
    if re.search(r'\bSCR\b',text,re.I):
        if re.search(r'\btake back\b',text,re.I) and re.search(r'\bcrafts?\b',text,re.I):
            return [card('SCR','art and craft pickup',date_hint(text,now))]
        if re.search(r'\bsubmit\b.*?\breport and plant\b',text,re.I):
            cutoff = re.search(r'\b(?:within|by)\s+('+TIME+r')',text,re.I)
            clock = parse_clock(cutoff[1]) if cutoff else ''
            return [card('SCR','report and plant submission / finalization',date_hint(text,now),clock)]
    if re.search(r'\bcome and finalize\b',text,re.I) and 'eligibility' in text.lower():
        return [card('','finalization',date_hint(text,now))]
    return []
