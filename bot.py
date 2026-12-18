import json
import runtime
import hybrid
import re
import sqlite3
from datetime import datetime, timedelta
from everyday import (FIELDS, academic, everyday_context, guidance, manual, normalize, relative_alarm,
                      shared_day_cards, starts_task)
from model import IST, TIME
from campus import BATCH, campus_cards
from workflow import Draft, due_at, missing, summary

HELP = ('DeadlineBro | Type a task or paste a notice. Try: Pay rent tomorrow at 6 pm\n'
        'add TITLE | save (confirm partial) | yes | cancel | later | pending | today | week\n'
        'edit [ID] task/date/time/subject | update ID | done ID | delete ID | batch A2 | save all | save 1')


def fields_for(row):
    if row['details']:
        return json.loads(row['details'])
    # Existing date-only tasks predate follow-ups. Preserve their no-alert behavior.
    due = datetime.fromisoformat(row['due'])
    return dict(subject='', task=row['title'], day=str(due.date()), end='',
                clock=due.strftime('%H:%M') if row['timed'] else 'none')


class Bot:
    def __init__(self, path):
        self.db = sqlite3.connect(path)
        self.db.row_factory = sqlite3.Row
        with self.db:
            run = self.db.execute
            run('BEGIN IMMEDIATE')
            run("""CREATE TABLE IF NOT EXISTS tasks(
                id INTEGER PRIMARY KEY AUTOINCREMENT, owner TEXT, title TEXT COLLATE NOCASE,
                due TEXT, timed INTEGER, created TEXT, done INTEGER DEFAULT 0,
                UNIQUE(owner,title,due,timed))""")
            if 'details' not in [r['name'] for r in run('PRAGMA table_info(tasks)')]:
                run('ALTER TABLE tasks ADD COLUMN details TEXT')
            if 'first_saved' not in [r['name'] for r in run('PRAGMA table_info(tasks)')]:
                run('ALTER TABLE tasks ADD COLUMN first_saved TEXT')
            run('CREATE TABLE IF NOT EXISTS alerts(task INTEGER, hours INTEGER, PRIMARY KEY(task,hours))')
            run('CREATE TABLE IF NOT EXISTS digest(owner TEXT PRIMARY KEY, day TEXT)')
            run('CREATE TABLE IF NOT EXISTS subjects(owner TEXT, name TEXT COLLATE NOCASE, PRIMARY KEY(owner,name))')
            run('CREATE TABLE IF NOT EXISTS batches(owner TEXT PRIMARY KEY, name TEXT)')
            runtime.initialize(self.db)
        self.drafts = {}
        self.reviews = {}

    def rows(self, owner):
        return self.db.execute('SELECT * FROM tasks WHERE owner=? AND done=0 ORDER BY due IS NULL,due,id',(owner,))

    def reply(self, owner, text, now, event_id=None):
        return runtime.process(self, owner, text, now, event_id)

    def tick(self, now, deliver):
        runtime.tick(self, now, deliver)

    def handle(self, owner, text, now):
        cmd = text.lower()
        run = self.db.execute
        if cmd=='engine':
            return hybrid.status()
        if cmd in ('help','hi','hello','start','/start'):
            return HELP
        if cmd in ('delete','done','update'):
            return f'Use {cmd} ID. Type pending to see task IDs.'
        if cmd == 'cancel':
            self.reviews.pop(owner,None)
            self.drafts.pop(owner,None)
            return 'Draft cleared.'
        active = self.drafts.get(owner)
        asking_date = (active and now-active.stamp<timedelta(minutes=15)
                       and active.questions[:1]==['day'])
        if cmd in ('pending','today','week') and not (cmd=='today' and asking_date):
            return self.listing(owner,cmd,now)
        subjects = [r[0] for r in run('SELECT name FROM subjects WHERE owner=? ORDER BY rowid DESC',(owner,))]
        if len(text)>4096:
            self.drafts.pop(owner,None)
            self.reviews.pop(owner,None)
            return 'Please send a shorter message.'
        hint = guidance(cmd) if not cmd.startswith('add ') else None
        if hint:
            return hint
        if cmd.startswith('add '):
            self.drafts.pop(owner,None)
            self.reviews.pop(owner,None)
            try:
                return self.preview(owner,manual(text[4:].strip(),now),now,subjects)
            except ValueError as error:
                return str(error)
        # "edit 1 item" reopens the preview. A bare time can then amend it.
        reopen = re.fullmatch(r'edit #?([0-9]{1,18})(?: item)?',cmd)
        if reopen:
            row = run('SELECT * FROM tasks WHERE id=? AND owner=? AND done=0',
                      (reopen[1],owner)).fetchone()
            if not row:
                return 'Task not found.'
            self.reviews.pop(owner,None)
            draft = Draft(fields_for(row),now,[],subjects,row['id'])
            self.drafts[owner] = draft
            return draft.prompt()+' You can also reply with a time.'
        edit = re.fullmatch(r'edit (?:#?([0-9]{1,18}) )?(task|subject|date|time)',cmd)
        if edit:
            if edit[1]:
                row = run('SELECT * FROM tasks WHERE id=? AND owner=? AND done=0',
                          (edit[1],owner)).fetchone()
                if not row:
                    return 'Task not found.'
                draft = Draft(fields_for(row),now,[],subjects,row['id'])
                self.reviews.pop(owner,None)
                self.drafts[owner] = draft
            else:
                draft = self.drafts.get(owner)
                if not draft or now-draft.stamp>=timedelta(minutes=15):
                    return 'No draft. Use edit ID time to change a saved task.'
            return draft.edit(FIELDS[edit[2]])
        if cmd.split(' ')[0] in ('edit','add'):
            return HELP
        match = re.fullmatch(r'(done|delete|update) #?([0-9]{1,18})', cmd)
        if match:
            action,key = match[1],int(match[2])
            row = run('SELECT * FROM tasks WHERE owner=? AND id=?',(owner,key)).fetchone()
            if not row:
                return 'Task not found.'
            if action=='update':
                self.reviews.pop(owner,None)
                fields = fields_for(row)
                if row['done'] or not missing(fields):
                    return 'No missing details.'
                draft = Draft(fields,now,missing(fields),subjects,key)
                self.drafts[owner] = draft
                return draft.prompt()
            if action=='delete':
                run('DELETE FROM tasks WHERE id=? AND owner=?',(key,owner))
                run('DELETE FROM alerts WHERE task=?',(key,))
            else:
                run('UPDATE tasks SET done=1 WHERE id=? AND owner=?',(key,owner))
            if owner in self.drafts and self.drafts[owner].key==key:
                self.drafts.pop(owner)
            return 'Deleted.' if action=='delete' else 'Completed.'

        review = self.reviews.pop(owner,None)
        if review and now-review[0]>=timedelta(minutes=15):
            review = None
        choice = re.fullmatch(r'(?:batch\s+)?(a[1-9]\d?)',cmd)
        batch = run('SELECT name FROM batches WHERE owner=?',(owner,)).fetchone()
        if cmd=='batch':
            if review:
                self.reviews[owner] = review
            return (batch[0] if batch else 'No batch')+'. Set with batch A2.'
        if choice and (cmd.startswith('batch ') or (review and isinstance(review[1],str))):
            name = choice[1].upper()
            run('INSERT OR REPLACE INTO batches VALUES(?,?)',(owner,name))
            self.drafts.pop(owner,None)
            if review and isinstance(review[1],str):
                return self.handle(owner,review[1],now)
            return 'Saved batch '+name+'. Forward the notice again.'
        if review and isinstance(review[1],list):
            cards = review[1]
            pick = re.fullmatch(r'(?:save )?([1-8])',cmd)
            if cmd in ('all','save all') or (cmd in ('both','save both') and len(cards)==2):
                chosen = cards
            elif pick and int(pick[1])<=len(cards):
                chosen = [cards[int(pick[1])-1]]
            else:
                self.reviews[owner] = review
                return 'Choose save all, an item number, or cancel.'
            return '\n'.join(self.save(owner,Draft(f,now,[],subjects),now) for f in chosen)
        if cmd in ('both','all'):
            return 'No active selection. Forward again.'
        if cmd.startswith('save '):
            return 'No active selection. Forward again.'
        draft = self.drafts.get(owner)
        text = normalize(text)
        has_batch = re.search(BATCH,text,re.I) and re.search(r'\blab\b',text,re.I)
        if has_batch and not batch:
            self.drafts.pop(owner,None)
            self.reviews[owner] = (now,text)
            return 'Which batch? Reply A1, A2 or A3. Change later with batch A2.'
        if cmd=='save' and draft and now-draft.stamp<timedelta(minutes=15):
            if not draft.fields['task']:
                return 'Give the task a name first. Type edit task.'
            self.drafts.pop(owner)
            return self.save(owner,draft,now)
        if cmd=='save':
            return 'No active draft. Type a task first.'
        if draft and now-draft.stamp>=timedelta(minutes=15):
            self.drafts.pop(owner)
            if cmd in ('yes','later','no fixed time') or cmd.isdigit():
                return 'Draft expired. Forward again.'
            draft = None
        if not draft and cmd in ('later','no fixed time'):
            return 'No active draft. Type a task first.'
        if cmd=='yes':
            if not draft:
                return 'No draft. Forward a message first.'
            if draft.questions:
                return 'No draft ready. '+draft.prompt()
            self.drafts.pop(owner)
            return self.save(owner,draft,now)
        try:
            if draft and not draft.questions and re.fullmatch(TIME,text,re.I):
                draft.edit('clock')
            if draft and draft.fields['end'] and cmd.startswith('date '):
                return draft.set_day(text[5:].strip(),now)
            if draft and draft.questions:
                if not starts_task(text) and not has_batch:
                    return draft.answer(text,now)
            self.drafts.pop(owner,None)
            alarm = relative_alarm(text,now)
            if alarm:
                return self.preview(owner,alarm,now,subjects)
            cards = shared_day_cards(text,now) or campus_cards(text,batch[0] if batch else None,now)
            if len(cards)>=2:
                self.reviews[owner] = (now,cards)
                action = 'save both' if len(cards)==2 else 'save all'
                previews = '\n'.join(f'{i}. {summary(card)}' for i,card in enumerate(cards,1))
                return previews+f'\nReply {action}, save 1 or another number. Fill gaps with update ID.'
            if cards:
                return self.preview(owner,cards[0],now,subjects)
            if everyday_context(text) and not re.search(
                    r'\b(?:cancelled|canceled|postponed|extended|rescheduled|do not)\b',text,re.I):
                return self.preview(owner,manual(text,now),now,subjects)
            guarded = re.search(r'\b(cancel\w*|marks|results?|extended|postpon\w*)\b',text,re.I)
            fields,used = hybrid.resolve(text,now,subjects,academic(text,subjects) or guarded)
            preview = self.preview(owner,fields,now,subjects)
            if used and owner in self.drafts:
                return 'CRF suggested '+', '.join(used)+'. Please check.\n'+preview
            return preview
        except ValueError as error:
            return str(error)+(' '+draft.prompt() if owner in self.drafts else '')

    def preview(self,owner,fields,now,subjects):
        due = due_at(fields)
        if due and due<=now:
            return 'This deadline has passed.'
        questions = missing(fields)
        if fields['end']:
            questions.remove('day')
        proposed = fields.pop('year_proposed',False)
        draft = Draft(fields,now,questions,subjects)
        self.drafts[owner] = draft
        return ('Please check the proposed year. ' if proposed else '')+draft.prompt()

    def save(self,owner,draft,now):
        f = draft.fields
        due = due_at(f)
        if due and due<=now and not draft.key:
            return 'Draft expired. Forward again.'
        title = (f['subject']+' '+f['task']).strip()
        details = json.dumps(f,sort_keys=True)
        run = self.db.execute
        if run('SELECT 1 FROM tasks WHERE owner=? AND lower(details)=lower(?) AND id!=?',
               (owner,details,draft.key)).fetchone():
            return 'Already recorded.'
        value = due.isoformat() if due else None
        params = (title,value,int(bool(due)),now.isoformat(),details,owner)
        key = draft.key
        changed = False
        if key:
            previous = run('SELECT due,created FROM tasks WHERE owner=? AND id=? AND done=0',
                           (owner,key)).fetchone()
            if not previous:
                return 'Task not found.'
            changed = previous['due']!=value
            if not changed:
                params = (title,value,int(bool(due)),previous['created'],details,owner)
            result = run('UPDATE OR IGNORE tasks SET first_saved=coalesce(first_saved,created),title=?,due=?,timed=?,created=?,details=? WHERE owner=? AND id=? AND done=0',params+(key,))
        else:
            result = run('INSERT OR IGNORE INTO tasks(title,due,timed,created,details,owner) VALUES(?,?,?,?,?,?)',params)
            key = result.lastrowid
        if not result.rowcount:
            return 'Already recorded or unavailable.'
        if draft.key and changed:
            run('DELETE FROM alerts WHERE task=?',(key,))
            run('DELETE FROM outbox WHERE owner=? AND token IN (?,?,?)',
                (owner,f'24:{key}',f'2:{key}',f'0:{key}'))
        if f['subject']:
            run('INSERT OR IGNORE INTO subjects VALUES(?,?)',(owner,f['subject']))
        return f'Saved #{key}. Type pending to review.'

    def listing(self,owner,cmd,now):
        lines = []
        today = str(now.date())
        last = str(now.date()+timedelta(days=6 if cmd=='week' else 0))
        for row in self.rows(owner):
            f = fields_for(row)
            end = f['end'] or f['day']
            if cmd!='pending' and (end<today or f['day']>last):
                continue
            due = due_at(f)
            late = (end and end<today) or (due and due<=now)
            label = summary(f)
            if not row['details']:
                label = label.removeprefix('[subject?] ')
            lines.append((f['day'] or '9999',f"#{row['id']} {label}"+(' [overdue]' if late else '')))
        return '\n'.join(line for _,line in sorted(lines)) or 'Nothing pending.'

    def reminders(self, owner, now):
        notices = []
        runtime.tick(self,now,lambda _,body: notices.append(body),only=owner)
        return notices

    def pending_notices(self, owner, now):
        today = str(now.date())
        notices, questions = {}, []
        for row in self.rows(owner):
            f = fields_for(row)
            created = datetime.fromisoformat(row['created'])
            key = row['id']
            first_saved = datetime.fromisoformat(row['first_saved'] or row['created'])
            if row['details'] and missing(f) and now.hour>=18 and first_saved.date()<now.date():
                names = {'day':'exact date','clock':'time'}
                gaps = ', '.join(names.get(k,k) for k in missing(f))
                soon = f['end'] and f['day']==str(now.date()+timedelta(days=1))
                questions.append(f'#{key} {summary(f)} - missing {gaps}'+(' (starts tomorrow)' if soon else ''))
            due = due_at(f)
            # A late addition missed both advance windows. Alert once at its deadline.
            if due and (f.get('alarm') or created > due-timedelta(hours=2)):
                if timedelta(0)<=now-due<timedelta(minutes=15) and not self.db.execute(
                        'SELECT 1 FROM alerts WHERE task=? AND hours=0',(key,)).fetchone():
                    notices[f'0:{key}'] = 'Due now: '+row['title']
                continue
            if not due or not timedelta(0)<due-now<=timedelta(hours=24):
                continue
            hours = 2 if due-now<=timedelta(hours=2) else 24
            if created<=due-timedelta(hours=hours):
                sent = self.db.execute('SELECT 1 FROM alerts WHERE task=? AND hours=?',
                                       (key,hours)).fetchone()
                if not sent:
                    notices[f"{hours}:{key}"] = f"Reminder #{key}: {row['title']} | {due:%d %b %Y %H:%M} IST"
        if questions and not self.db.execute(
                'SELECT 1 FROM digest WHERE owner=? AND day>=?',(owner,today)).fetchone():
            notices['daily:'+today] = 'Daily check-in. Type update ID\n'+'\n'.join(questions)
        return notices


if __name__ == '__main__':
    from simulator import run
    run(Bot, HELP)
