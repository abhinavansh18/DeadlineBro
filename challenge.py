"""DeadlineBro public beta challenge. No network calls or persistent task data."""
import sys
import re
import platform
from contextlib import closing
from datetime import datetime, timedelta
from pathlib import Path

from bot import Bot, IST
from hybrid import status

VERSION = 'v0.1.0-beta.4'
ISSUES = 'https://github.com/abhinavansh18/DeadlineBro/issues/new?template=beta.md'
START = datetime(2026,12,18,17,tzinfo=IST)
CASES = [
    ('CRF course and worksheet', ['Submit ECE302 worksheet 2 by tomorrow at 5 pm','yes','pending'],
     ['ECE302 worksheet 2 | 19 Dec 2026 | 17:00 IST']),
    ('Client deadline', ['Prepare AI project proposal by Monday at 4 pm','yes','pending'],
     ['Prepare AI project proposal | 21 Dec 2026 | 16:00 IST']),
    ('Household renewal', ['Renew home insurance by 5 January','save','pending'],
     ['Renew home insurance | 05 Jan 2027 | time pending']),
    ('Today as an answer', ['Call Mom at 8','today','pm','yes','pending'],
     ['Call Mom | 18 Dec 2026 | 20:00 IST']),
    ('Two tasks', ['Tomorrow call Jo at 9 am and buy milk at 4 pm','both','pending'],
     ['call Jo | 19 Dec 2026 | 09:00 IST','buy milk | 19 Dec 2026 | 16:00 IST']),
    ('Day after tomorrow', ['Dentist day after tomorrow at 11 am','yes','pending'],
     ['Dentist | 20 Dec 2026 | 11:00 IST']),
    ('Missing details', ['Book haircut','save','pending'],
     ['Book haircut | date pending | time pending']),
    ('Five-minute reminder', ['Remind me in 5 minutes to stretch','yes','/advance 5'],
     ['Due now: stretch']),
]
RATINGS = {'1':'Worked as expected','2':'Date or time was wrong','3':'Task text was wrong',
           '4':'Lost conversation context','5':'Something else','skip':'Skipped'}


def check_examples():
    results = []
    for name,steps,expected in CASES:
        try:
            bot = Bot(':memory:')
            with closing(bot.db):
                for step in steps:
                    if step=='/advance 5':
                        output = '\n'.join(bot.reminders('demo',START+timedelta(minutes=5)))
                    else:
                        output = bot.reply('demo',step,START)
            passed = all(item in output for item in expected) and len(output.splitlines())==len(expected)
        except Exception as error:
            # No exception messages or tracebacks in shared output.
            output,passed = type(error).__name__,False
        results.append((name,passed,output))
    return results


def report(results,rating):
    lines = [f'DeadlineBro {VERSION} | {platform.system()} | Python {platform.python_version()}',
             'Engine: '+status(),
             f'Built-in checks: {sum(ok for _,ok,_ in results)}/{len(results)}']
    for name,ok,output in results:
        lines.append(('PASS ' if ok else 'FAIL ')+name)
        if not ok:
            lines.append('Observed on fictional example: '+output)
    lines.append('My own test: '+RATINGS[rating])
    return '\n'.join(lines)


def ask(prompt,default):
    try:
        return input(prompt).strip()
    except (EOFError,KeyboardInterrupt):
        return default


def play():
    print('DeadlineBro | Can you break it?\nEight fictional examples use a fixed clock.')
    print('Engine:',status())
    results = check_examples()
    for (name,ok,output),(_,steps,_) in zip(results,CASES):
        print('\n'+('PASS' if ok else 'FAIL'),name,'|',' -> '.join(steps))
        print(output)
    rating = 'skip'
    if '--checks-only' not in sys.argv:
        print('\nYour turn. Use a made-up task. Try typing it the way you would text a friend.')
        print('Try: Renew insurance by 5 January, or Send client quote by EOD')
        print('Answer the bot, then type yes and pending. Type /finish to get your report.')
        print('This round uses the current time in India. Chat stays in memory.')
        print('Type /advance 5 to simulate five minutes. Reminders are checked on input.')
        offset = timedelta()
        bot = Bot(':memory:')
        with closing(bot.db):
            while True:
                text = ask('You > ','/finish')
                if text.lower() in ('/finish','/exit'):
                    break
                if not text:
                    continue
                try:
                    if re.fullmatch(r'/advance [0-9]{1,6}',text):
                        offset += timedelta(minutes=int(text.split()[1]))
                    else:
                        print('Bro >',bot.reply('demo',text,datetime.now(IST)+offset))
                    for notice in bot.reminders('demo',datetime.now(IST)+offset):
                        print('Bro >',notice)
                except Exception:
                    print('That input caused an error. Choose 5 in the feedback menu.')
                    break
        print('How did your task go?')
        for key,label in RATINGS.items():
            print(key,label)
        rating = ask('Choice [skip] > ','skip') or 'skip'
        while rating not in RATINGS:
            rating = ask('Enter 1-5 or skip > ','skip') or 'skip'
    return report(results,rating)


if __name__=='__main__':
    result = play()
    print('\n--- COPY FROM HERE ---\n'+result+'\n--- END REPORT ---')
    try:
        with Path('deadlinebro-report.txt').open('x',encoding='utf-8') as out:
            out.write(result+'\n')
        print('Saved deadlinebro-report.txt in your current folder.')
    except OSError:
        print('No new file written. Copy the current report above. Existing files are preserved.')
    print('Nothing uploaded. Review before sharing by DM or public GitHub issue:')
    print(ISSUES)
