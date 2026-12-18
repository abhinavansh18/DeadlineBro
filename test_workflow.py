import unittest
from datetime import timedelta, datetime
from tempfile import TemporaryDirectory
from pathlib import Path
import sqlite3
from bot import Bot, IST

START = datetime(2026,12,18,17,tzinfo=IST)


class Workflow(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir='.')
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name)/'trial.db'
        self.open_bot()
        self.now = START

    def open_bot(self):
        self.bot = Bot(self.path)
        self.addCleanup(self.bot.db.close)

    def say(self, text, owner='a'):
        return self.bot.reply(owner,text,self.now)

    def notices(self, days, hours=1, minutes=0):
        return self.bot.reminders('a', START+timedelta(days=days,hours=hours,minutes=minutes))

    def test_range(self):
        self.assertIn('subject', self.say('Complete assignment 2 and submit it next week').lower())
        self.assertIn('21 Dec 2026',self.say('Cyber Security'))
        self.say('later')
        self.assertIn('Saved', self.say('yes'))
        self.assertIn('27 Dec 2026',self.say('pending'))
        self.assertIn('tomorrow', self.notices(2)[0])
        self.now += timedelta(days=4)
        self.assertIn('21 Dec 2026',self.say('today'))
        self.assertIn('Cyber Security',self.say('quiz next week'))
        self.assertNotIn('Cyber Security',self.say('quiz next week','b'))

    def test_sunday_monday(self):
        self.now += timedelta(days=2)
        self.assertIn('27 Dec 2026',self.say('OS quiz next week'))
        self.now += timedelta(days=1)
        self.assertIn('03 Jan 2027',self.say('OS quiz next week'))
        self.assertIn('clarify',self.say('OS quiz by next week').lower())

    def test_digest(self):
        for message in ['OS quiz','DBMS lab']:
            self.say(message)
            self.say('later')
            self.say('later')
            self.assertIn('Saved',self.say('yes'))
        self.assertFalse(self.notices(0))
        self.assertFalse(self.notices(1,0,59))
        alerts = self.notices(1)
        self.assertEqual(len(alerts),1)
        self.assertIn('OS quiz',alerts[0])
        self.assertIn('DBMS lab',alerts[0])
        self.bot.db.close()
        self.open_bot()
        self.assertFalse(self.notices(1))
        self.assertEqual(len(self.notices(4)),1)
        self.say('done 1')
        self.say('delete 2')
        self.assertFalse(self.notices(5))

    def test_update(self):
        self.say('OS quiz')
        self.say('later')
        self.say('later')
        self.say('yes')
        self.assertIn('not found', self.say('update 1','b'))
        self.say('update 1')
        self.say('23/12/2026')
        self.say('5 pm')
        self.assertNotIn('23 Dec',self.say('pending'))
        self.assertIn('Saved #1',self.say('yes'))
        self.assertFalse(self.notices(1))
        self.assertIn('Reminder',self.notices(4,0)[0])

    def test_date_only(self):
        self.say('DBMS assignment 2 due tomorrow')
        self.say('no fixed time')
        self.say('yes')
        self.assertIn('19 Dec',self.say('pending'))
        self.assertFalse(self.notices(1))

    def test_legacy(self):
        db = sqlite3.connect(':memory:')
        db.execute('CREATE TABLE tasks(id INTEGER PRIMARY KEY,owner TEXT,title TEXT,due TEXT,timed INTEGER,created TEXT,done INTEGER DEFAULT 0)')
        db.execute("INSERT INTO tasks VALUES(7,'a','CN quiz',?,0,?,0)",(START.isoformat(),START.isoformat()))
        db.commit()
        db.backup(self.bot.db)
        db.close()
        self.bot.db.close()
        self.open_bot()
        self.assertIn('#7 CN quiz',self.say('pending'))

    def test_replace_range(self):
        self.say('DBMS quiz next week')
        self.assertIn('24 Dec', self.say('date 24/12/2026'))
        self.say('no fixed time')
        self.say('yes')
        self.assertFalse(self.notices(1))
        self.assertIn('24 Dec',self.say('pending'))

    def test_partial_edit_does_not_silence_digest(self):
        self.say('DBMS quiz')
        self.say('later')
        self.say('later')
        self.say('yes')
        self.now += timedelta(days=1)
        self.say('update 1')
        self.say('24/12/2026')
        self.say('later')
        self.say('yes')
        self.assertEqual(1,len(self.notices(1)))

    def test_choices_and_cancellation(self):
        self.say('OS quiz on 21/12/2026 at 5 pm')
        self.say('yes')
        self.assertIn('1 OS',self.say('Assignment 2'))
        self.assertIn('OS Assignment 2',self.say('1'))
        self.assertIn('19 Dec',self.say('2'))
        self.say('1')
        self.say('cancel')
        self.assertNotIn('Assignment',self.say('pending'))

    def test_new_forward_during_question(self):
        self.say('DBMS quiz')
        self.assertIn('CN lab',self.say('CN lab'))
        self.assertNotIn('DBMS',self.say('later'))

    def test_dont_learn_invalid_subject(self):
        self.say('assignment 2')
        self.assertIn('subject',self.say('DBMS and OS').lower())
        self.assertIn('subject',self.say('yes').lower())

    def test_skip_everything(self):
        self.say('Assignment 2')
        for _ in range(3):
            self.say('later')
        self.say('yes')
        self.assertIn('subject, exact date, time',self.notices(1)[0])
        self.assertFalse(self.bot.reminders('b',self.now+timedelta(days=1,hours=1)))
