"""Inspect a local, anonymized diagnostic set without writing bot state."""
import json
from collections import Counter
from datetime import datetime
from pathlib import Path

from bot import Bot
from model import IST, actionable, extract

REFERENCE = datetime(2026, 12, 18, 20, 57, tzinfo=IST)


def inspect(rows):
    counts = Counter()
    for row in rows:
        text = row['text']
        intent = actionable(text)
        counts['positive intent'] += int(intent)
        try:
            fields = extract(text, REFERENCE)
        except ValueError as error:
            status = 'rejected'
            result = str(error)
        else:
            status = 'parsed'
            result = str(fields)
        counts[status] += 1
        bot = Bot(':memory:')
        batch = 'A3' if row['id']==6 else 'A2'
        try:
            bot.reply('trial','batch '+batch,REFERENCE)
            preview = bot.reply('trial',text,REFERENCE)
            if 'trial' in bot.drafts or 'trial' in bot.reviews:
                counts['bot previews'] += 1
        finally:
            bot.db.close()
        print('Bot',batch,preview)
        print(row['id'], intent, status, result)
        print('  Review against', row['expected'])
    return counts


if __name__ == '__main__':
    path = Path(__file__).with_name('campus.local.json')
    if not path.exists():
        raise SystemExit('Missing local campus.local.json. See README.md.')
    print(inspect(json.loads(path.read_text(encoding='utf-8-sig'))))
