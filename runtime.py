"""Single-process SQLite conversation journal and local reminder delivery."""
import json
from dataclasses import asdict
from datetime import datetime, timedelta

from workflow import Draft
from model import IST


def initialize(db):
    db.execute("""CREATE TABLE IF NOT EXISTS conversations(
        owner TEXT PRIMARY KEY, stamp TEXT NOT NULL, kind TEXT, payload TEXT)""")
    db.execute("""CREATE TABLE IF NOT EXISTS receipts(
        owner TEXT, event TEXT, response TEXT, PRIMARY KEY(owner,event))""")
    db.execute("""CREATE TABLE IF NOT EXISTS outbox(
        owner TEXT, token TEXT, attempts INTEGER, retry TEXT, PRIMARY KEY(owner,token))""")


def restore(bot, owner):
    row = bot.db.execute('SELECT * FROM conversations WHERE owner=?',(owner,)).fetchone()
    bot.drafts.pop(owner,None)
    # Raw notices awaiting a batch choice deliberately stay in memory only.
    current = bot.reviews.get(owner)
    if current and isinstance(current[1],list):
        bot.reviews.pop(owner)
    if not row:
        return
    stamp = datetime.fromisoformat(row['stamp'])
    payload = json.loads(row['payload'])
    if row['kind']=='draft':
        bot.drafts[owner] = Draft(stamp=stamp,**payload)
    else:
        bot.reviews[owner] = (stamp,payload)


def persist(bot, owner):
    draft = bot.drafts.get(owner)
    review = bot.reviews.get(owner)
    if draft:
        payload = asdict(draft)
        stamp = payload.pop('stamp')
        kind = 'draft'
    elif review and isinstance(review[1],list):
        stamp,payload = review
        kind = 'cards'
    else:
        bot.db.execute('DELETE FROM conversations WHERE owner=?',(owner,))
        return
    bot.db.execute('INSERT OR REPLACE INTO conversations VALUES(?,?,?,?)',
                   (owner,stamp.isoformat(),kind,json.dumps(payload)))


def process(bot, owner, text, now, event_id):
    with bot.db:
        bot.db.execute('BEGIN IMMEDIATE')
        if event_id is not None:
            if not isinstance(event_id,str) or not 1<=len(event_id)<=256:
                raise ValueError('Invalid event ID')
            prior = bot.db.execute('SELECT response FROM receipts WHERE owner=? AND event=?',
                                   (owner,event_id)).fetchone()
            if prior:
                return prior[0]
        restore(bot,owner)
        result = bot.handle(owner,text.strip(),now.astimezone(IST))
        persist(bot,owner)
        if event_id is not None:
            bot.db.execute('INSERT INTO receipts VALUES(?,?,?)',(owner,event_id,result))
        return result


def tick(bot, now, deliver, only=None):
    """One local dispatcher. Recompute bodies on retry to exclude obsolete tasks."""
    now = now.astimezone(IST)
    run = bot.db.execute
    cutoff = now-timedelta(minutes=15)
    with bot.db:
        run('DELETE FROM conversations WHERE stamp<=?',(cutoff.isoformat(),))
    for owner,draft in list(bot.drafts.items()):
        if draft.stamp<=cutoff:
            del bot.drafts[owner]
    for owner,(stamp,_) in list(bot.reviews.items()):
        if stamp<=cutoff:
            del bot.reviews[owner]
    owners = [only] if only is not None else [
        r[0] for r in run('SELECT owner FROM tasks WHERE done=0 UNION SELECT owner FROM outbox')]
    for owner in owners:
        with bot.db:
            pending = bot.pending_notices(owner,now)
            for row in run('SELECT token FROM outbox WHERE owner=?',(owner,)).fetchall():
                if row[0] not in pending:
                    run('DELETE FROM outbox WHERE owner=? AND token=?',(owner,row[0]))
            for token in pending:
                run('INSERT OR IGNORE INTO outbox VALUES(?,?,0,?)',(owner,token,now.isoformat()))
        jobs = run('SELECT token,attempts FROM outbox WHERE owner=? AND retry<=?',
                   (owner,now.isoformat())).fetchall()
        for token,attempts in jobs:
            try:
                deliver(owner,pending[token])
            except OSError:
                retry = now+timedelta(seconds=min(300,15*2**min(attempts,5)))
                with bot.db:
                    run('UPDATE outbox SET attempts=attempts+1,retry=? WHERE owner=? AND token=?',
                        (retry.isoformat(),owner,token))
                continue
            with bot.db:
                kind,key = token.split(':',1)
                if kind=='daily':
                    run('INSERT OR REPLACE INTO digest VALUES(?,?)',(owner,key))
                else:
                    run('INSERT OR IGNORE INTO alerts VALUES(?,?)',(int(key),int(kind)))
                run('DELETE FROM outbox WHERE owner=? AND token=?',(owner,token))
