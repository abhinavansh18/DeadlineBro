import unittest
from datetime import datetime, timedelta
from pathlib import Path
from tempfile import TemporaryDirectory

from bot import Bot, IST

NOW = datetime(2026, 12, 18, 17, tzinfo=IST)
EVENING = NOW + timedelta(days=1, hours=1)
NOTICE = 'DBMS assignment 2 due 22/12/2026 at 5 PM'


class RuntimeTests(unittest.TestCase):
    def setUp(self):
        folder = TemporaryDirectory(dir='.')
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / 'test.sqlite3'
        self.bot = Bot(self.path)
        self.addCleanup(lambda: self.bot.db.close())

    def restart(self):
        self.bot.db.close()
        self.bot = Bot(self.path)

    def partial(self):
        for text in ('DBMS quiz', 'later', 'later', 'yes'):
            self.bot.reply('a', text, NOW)

    def test_restart(self):
        self.bot.reply('a', NOTICE, NOW)
        self.restart()
        self.assertIn('No draft', self.bot.reply('b', 'yes', NOW))
        self.assertIn('Saved', self.bot.reply('a', 'yes', NOW))

    def test_expiry(self):
        self.bot.reply('a', NOTICE, NOW)
        self.restart()
        self.assertIn('expired', self.bot.reply('a', 'yes', NOW+timedelta(minutes=15)))

    def test_two_cards(self):
        self.bot.reply('a', 'Today finalize DSDV IA marks by submitting both Assignment 1 & 2', NOW)
        self.restart()
        self.assertEqual(2,self.bot.reply('a','save both',NOW).count('Saved'))

    def test_replay_does_not_confirm_a_new_draft(self):
        self.bot.reply('a', NOTICE, NOW)
        first = self.bot.reply('a', 'yes', NOW, event_id='abc')
        self.restart()
        self.bot.reply('a', NOTICE.replace('DBMS','OS'), NOW)
        self.assertEqual(first,self.bot.reply('a','yes',NOW,event_id='abc'))
        self.assertNotIn('OS',self.bot.reply('a','pending',NOW))
        self.assertIn('Saved',self.bot.reply('a','yes',NOW))

    def test_idle_clock(self):
        self.partial()
        sent = []
        deliver = lambda user,body: sent.append((user,body))
        self.bot.tick(EVENING-timedelta(seconds=1), deliver)
        self.assertFalse(sent)
        self.bot.tick(EVENING, deliver)
        self.restart()
        self.bot.tick(EVENING, deliver)
        self.assertEqual(len(sent),1)
        self.assertIn('Daily check-in',sent[0][1])

    def test_retry_and_stale(self):
        self.partial()
        def failed(owner, body):
            raise OSError('test')
        self.bot.tick(EVENING, failed)
        self.restart()
        sent = []
        self.bot.tick(EVENING+timedelta(minutes=5),lambda _,body: sent.append(body))
        self.assertEqual(len(sent),1)
        self.bot.tick(EVENING+timedelta(days=1), failed)
        self.bot.reply('a','done 1',EVENING+timedelta(days=1))
        self.bot.tick(EVENING+timedelta(days=1,minutes=5),lambda _,body: sent.append(body))
        self.assertEqual(len(sent),1)

    def test_console_timer_without_typing(self):
        from queue import Empty
        from simulator import serve
        for text in ('DBMS quiz', 'later', 'later', 'yes'):
            self.bot.reply('demo', text, NOW)
        class Idle:
            polls = 0

            def get(self,timeout):
                self.polls += 1
                if self.polls == 1:
                    raise Empty()
                return '/exit'
        clock = iter([EVENING-timedelta(seconds=1),EVENING])
        sent = []
        serve(self.bot,Idle(),lambda: next(clock),sent.append)
        self.assertEqual(len(sent),1)
        self.assertIn('Daily check-in',sent[0])

    def test_offline_model(self):
        import model
        self.assertEqual(model.train(),model.load_model())
        self.assertIsNone(model.load_model(self.path.parent/'absent.json'))
