"""Local console adapter. Only the main thread touches SQLite."""
import os
import re
import sys
from datetime import datetime, timedelta
from pathlib import Path
from queue import Empty, Queue
from threading import Thread

from model import IST


def read_lines(messages):
    try:
        for line in sys.stdin:
            text = line.strip()
            messages.put(text)
            if text == '/exit':
                return
    finally:
        messages.put('/exit')


def serve(bot, messages, clock, output, interval=15):
    offset = timedelta()
    while True:
        now = clock()+offset
        for notice in bot.reminders('demo',now):
            output(notice)
        try:
            text = messages.get(timeout=interval)
        except Empty:
            continue
        if text == '/exit':
            return
        if re.fullmatch(r'/advance [0-9]{1,6}',text):
            offset += timedelta(minutes=int(text.split()[1]))
            output(f'{clock()+offset:%d %b %Y %H:%M} IST')
        elif text:
            output(bot.reply('demo',text,clock()+offset))


def run(factory, help_text):
    default = Path(__file__).with_name('local.sqlite3')
    path = ':memory:' if '--demo' in sys.argv else os.getenv('DEADLINE_DB',default)
    bot = factory(path)
    messages = Queue()
    print(help_text, '\nLocal simulation. /advance 60 skips 60 minutes. /exit quits.',flush=True)
    Thread(target=read_lines,args=(messages,),daemon=True).start()
    try:
        serve(bot,messages,lambda: datetime.now(IST),lambda line: print(line,flush=True))
    except KeyboardInterrupt:
        pass
    finally:
        bot.db.close()
