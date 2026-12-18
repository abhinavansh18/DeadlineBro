import unittest
from datetime import datetime
from bot import Bot, IST

NOTICE = ('Tomorrow practice lab for BEC591\nA1 batch 9-11 am\n'
          'A2 batch 11-1pm.\nFinalize the coursework marks and submit Assignment 2 by 14th February.')


class Campus(unittest.TestCase):
    def setUp(self):
        self.bot = Bot(':memory:')
        self.addCleanup(self.bot.db.close)

    def say(self,text,user='a'):
        return self.bot.reply(user,text,datetime(2026,12,18,20,57,tzinfo=IST))

    def test_both(self):
        self.assertIn('Which batch',self.say(NOTICE))
        preview = self.say('A1')
        for value in ['BEC591','09:00','19 Dec','14th February','Assignment 2','save both']:
            self.assertIn(value,preview)
        self.assertNotIn('A2',preview)
        self.assertEqual('Nothing pending.',self.say('pending'))
        self.assertEqual(2,self.say('save both').count('Saved'))
        self.assertIn('date pending',self.say('pending'))
        self.assertIn('Which batch',self.say(NOTICE,'b'))
        self.assertIn('09:00',self.say(NOTICE))
        self.say('batch A2')
        self.assertIn('11:00',self.say(NOTICE))
        self.assertNotIn('09:00',self.say(NOTICE))

    def test_select(self):
        self.say('batch A2')
        self.say(NOTICE)
        self.say('save 2')
        self.assertIn('Assignment 2',self.say('pending'))
        self.assertNotIn('BEC591',self.say('pending'))

    def test_marks(self):
        preview = self.say('Today finalize DSDV IA marks by submitting both Assignment 1 & 2')
        self.assertIn('Assignment 1',preview)
        self.assertIn('Assignment 2',preview)
        self.assertNotIn('Review', self.say('DBMS quiz marks announced today'))

    def test_ambiguous(self):
        self.say('batch A2')
        preview = self.say('DSDV lab internals tomorrow A1 batch 8:30 to 10:30 A2 batch 10:30 to 11:30')
        self.assertIn('10:30 to 11:30',preview)
        self.assertIn('time pending',preview)
        self.assertNotIn('8:30',preview)
        self.assertIn('A3',self.say('A3 batch Analog lab IA at 11.45 in room 218'))
        self.assertIn('No draft',self.say('yes'))

    def test_scr(self):
        preview = self.say("Submit the report and plant tomorrow for SCR by 11am.")
        self.assertIn('11:00',preview)
        self.assertIn('report and plant',preview)
        self.say('cancel')
        self.assertIn('pickup',self.say('Please take back your SCR crafts'))
        self.say('cancel')
        self.assertIn('subject',self.say('Come and finalize to confirm eligibility').lower())

    def test_negative_and_expiry(self):
        self.say('batch A2')
        self.assertNotIn('save both',self.say('Do not submit! '+NOTICE))
        self.say(NOTICE)
        later = datetime(2026,12,18,21,15,tzinfo=IST)
        self.assertNotIn('Saved',self.bot.reply('a','save both',later))
        self.assertEqual('Nothing pending.',self.say('pending'))
