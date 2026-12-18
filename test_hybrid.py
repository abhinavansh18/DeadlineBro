import unittest
from datetime import datetime
from unittest.mock import patch
from bot import Bot, IST

SAMPLE = 'Submit ECE302 worksheet 2 by tomorrow at 5 pm'


class HybridTest(unittest.TestCase):
    def setUp(self):
        self.bot = Bot(':memory:')
        self.addCleanup(self.bot.db.close)

    def say(self,text):
        return self.bot.reply('tester',text,datetime(2026,12,18,17,tzinfo=IST))

    def test_model_and_rules(self):
        preview = self.say(SAMPLE)
        self.assertIn('ECE302 worksheet 2 | 19 Dec 2026 | 17:00 IST',preview)
        self.assertIn('CRF',preview)
        self.assertEqual('Nothing pending.',self.say('pending'))
        self.say('yes')
        self.assertIn('ECE302 worksheet 2',self.say('pending'))

    def test_missing_subject(self):
        self.assertIn('Network Theory assignment 2',self.say('Submit Network Theory assignment 2 by tomorrow at 5 pm'))

    def test_missing_model(self):
        with patch('hybrid.get_model',return_value=None):
            self.assertIn('subject?',self.say('Submit Network Theory assignment 2 by tomorrow at 5 pm'))
            self.assertIn('rules',self.say('engine').lower())

    def test_disagreement(self):
        with patch('hybrid.predict',return_value=[('SUBJECT','Wrong'),('DATE','yesterday'),('CUTOFF','1 pm')]):
            self.assertIn('DBMS quiz | 19 Dec 2026 | 17:00',self.say('DBMS quiz tomorrow at 5pm'))

    def test_manual_title_preserved(self):
        self.assertIn('Send client report',self.say('Send client report tomorrow at 6pm'))
