import unittest
from datetime import datetime, timedelta
from bot import Bot, IST

START = datetime(2026,12,18,17,tzinfo=IST)
MSG = 'Submit DBMS assignment 2 by 20 December 2026 at 5 PM'


class TestBot(unittest.TestCase):
    def setUp(self):
        self.b = Bot(':memory:')
        self.addCleanup(self.b.db.close)

    def say(self, text, owner='a', at=START):
        return self.b.reply(owner,text,at)

    def save(self):
        self.assertIn('17:00 IST',self.say(MSG))
        self.assertIn('Saved',self.say('yes'))

    def test_confirmation(self):
        self.say(MSG)
        self.assertEqual(self.say('pending'),'Nothing pending.')
        self.assertIn('No draft',self.say('yes','b'))
        self.say('cancel')
        self.assertIn('No draft',self.say('yes'))
        self.say(MSG)
        self.assertIn('expired',self.say('yes',at=START+timedelta(minutes=15)))

    def test_duplicate(self):
        self.save()
        self.say(MSG.upper())
        self.assertIn('Already',self.say('yes'))
        self.assertEqual(self.say('week').count('#'),1)

    def test_isolation(self):
        self.save()
        self.assertEqual(self.say('pending','b'),'Nothing pending.')
        for action in ['done 1','delete 1']:
            self.assertIn('not found',self.say(action,'b'))
        self.assertIn('DBMS',self.say('pending'))
        self.assertIn('Deleted',self.say('delete 1'))
        self.assertEqual(self.say('pending'),'Nothing pending.')

    def test_alerts(self):
        self.save()
        for hour,expected in [(23,0),(24,1),(24,0),(45,0),(46,1),(46,0),(48,0)]:
            self.assertEqual(len(self.b.reminders('a',START+timedelta(hours=hour))),expected)

    def test_complete(self):
        self.save()
        self.say('done #1')
        self.assertFalse(self.b.reminders('a',START+timedelta(days=1)))

    def test_date_only(self):
        self.assertIn('no alerts',self.say('OS internal 2 on 19/12/2026'))
        self.say('no fixed time')
        self.assertIn('Saved',self.say('yes'))
        self.assertIn('19 Dec',self.say('pending'))
        self.assertFalse(self.b.reminders('a',START))
        self.assertEqual(self.say('today'),'Nothing pending.')

    def test_invalid_clears_draft(self):
        for item in ['31/02/2027','tomorrow','17/12/2026','20/12/2026 at 25:00',
                     '20/12/2026 and 21/12/2026','extended to 22/12/2026']:
            self.say(MSG)
            self.say('OS quiz '+item)
            self.assertIn('No draft',self.say('yes'),item)

    def test_restart(self):
        from tempfile import TemporaryDirectory
        from pathlib import Path
        with TemporaryDirectory(dir='.') as folder:
            path = Path(folder)/'test.sqlite3'
            first = Bot(path)
            first.reply('a',MSG,START)
            first.reply('a','yes',START)
            first.reminders('a',START+timedelta(hours=24))
            first.db.close()
            second = Bot(path)
            try:
                self.assertIn('DBMS',second.reply('a','pending',START))
                self.assertFalse(second.reminders('a',START+timedelta(hours=24)))
                self.assertEqual(len(second.reminders('a',START+timedelta(hours=46))),1)
            finally:
                second.db.close()
