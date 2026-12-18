import unittest
from datetime import datetime, timedelta
from bot import Bot, IST

NOW = datetime(2026,12,18,17,tzinfo=IST)


class Everyday(unittest.TestCase):
    def setUp(self):
        self.bot = Bot(':memory:')
        self.addCleanup(self.bot.db.close)

    def say(self,text,owner='me'):
        return self.bot.reply(owner,text,NOW)

    def test_everyday(self):
        self.assertIn('DeadlineBro',self.say('help'))
        for text in ['Pay electricity bill tomorrow at 6 pm','Send client report tomorrow at 6 pm']:
            preview = self.say(text)
            self.assertIn(text.split(' tomorrow')[0],preview)
            self.assertIn('19 Dec 2026',preview)
            self.assertIn('18:00',preview)
            self.assertNotIn('subject',preview)
            self.assertIn('Saved',self.say('yes'))
        self.assertNotIn('Daily check',str(self.bot.reminders('me',NOW+timedelta(hours=25))))

    def test_save_now_and_complete(self):
        self.assertIn('save',self.say('Book dentist appointment'))
        self.assertEqual('Nothing pending.',self.say('pending'))
        self.assertIn('Saved',self.say('save'))
        digest = self.bot.reminders('me',NOW+timedelta(hours=25))[0]
        self.assertIn('exact date, time',digest)
        self.assertNotIn('subject',digest)
        self.assertIn('date',self.say('update 1'))
        self.say('tomorrow')
        self.say('no fixed time')
        self.say('yes')
        self.assertFalse(self.bot.reminders('me',NOW+timedelta(hours=49)))

    def test_correct(self):
        self.say('DBMS assignment 2 due tomorrow at 5pm')
        self.say('edit subject')
        self.assertIn('Physics',self.say('Physics'))
        self.say('yes')
        self.assertIn('not found',self.say('edit 1 time','other'))
        self.say('edit 1 time')
        self.say('6 pm')
        self.assertIn('17:00',self.say('pending'))
        self.say('yes')
        self.assertIn('18:00',self.say('pending'))
        self.assertIn('Physics',self.say('Assignment 3'))
        self.assertNotIn('Physics',self.say('Assignment 3','other'))

    def test_save_forward(self):
        self.say('Assignment 2')
        self.assertIn('Saved',self.say('save'))
        self.assertIn('Assignment 2',self.say('pending'))

    def test_manual_override(self):
        self.say('Assignment 1')
        self.assertIn('Review project budget',self.say('add Review project budget tomorrow at 9am'))
        self.say('yes')
        self.assertNotIn('Assignment',self.say('pending'))
        self.assertIn('Review project budget',self.say('pending'))

    def test_no_empty_task(self):
        self.say('tomorrow at 6pm')
        self.assertNotIn('Saved',self.say('save'))
        self.assertEqual('Nothing pending.',self.say('pending'))

    def test_new_schedule_after_reminder(self):
        self.say('Call dentist tomorrow at 5 pm')
        self.say('yes')
        self.assertEqual(1,len(self.bot.reminders('me',NOW)))
        self.say('edit 1 date')
        self.say('21/12/2026')
        self.say('yes')
        self.assertEqual(1,len(self.bot.reminders('me',NOW+timedelta(days=2))))

    def test_personal_title_with_punctuation(self):
        self.say('add Call clinic tomorrow')
        self.say('edit task')
        self.assertIn("Call Dr. Rao's office",self.say("Call Dr. Rao's office"))
        self.say('save')
        self.assertIn("Call Dr. Rao's office",self.say('pending'))

    def test_keep_personal_private(self):
        self.say('add Pick up keys')
        self.say('save')
        self.assertEqual('Nothing pending.',self.say('pending','other'))
        self.assertEqual(0,self.bot.db.execute('SELECT count(*) FROM subjects').fetchone()[0])

    def test_chat_replay(self):
        self.say('call dentist')
        self.assertIn('20 Dec 2026',self.say('20/12/26'))
        self.assertIn('Saved',self.say('save'))
        preview = self.say('Send client report tomorrow at 6')
        self.assertIn('6 AM',preview)
        self.assertIn('6 PM',preview)
        self.assertNotIn('report at 6',preview)
        self.assertIn('18:00',self.say('6 is the time its 6 pm'))
        self.assertIn('Saved',self.say('yes'))
        self.assertIn('Send client report | 19 Dec 2026 | 18:00 IST',self.say('pending'))
        self.assertIn('call dentist | 20 Dec 2026',self.say('pending'))

    def test_partial_hour(self):
        self.say('Call Mum on 21/12/26 at 6')
        self.say('save')
        self.assertIn('6 PM',self.say('update 1'))
        self.assertIn('06:00',self.say('am'))
        self.say('yes')
        self.assertIn('21 Dec 2026 | 06:00',self.say('pending'))

    def test_multiple_times(self):
        self.say('Call dentist tomorrow at 6')
        self.assertNotIn('Review:',self.say('6 am or 6 pm'))
        self.assertNotIn('Saved',self.say('yes'))
        self.assertIn('18:00',self.say('2'))

    def test_dates(self):
        self.say('call dentist')
        self.assertIn('Invalid calendar',self.say('31/02/27'))
        self.assertIn('passed',self.say('20/12/25'))
        self.assertIn('20 Dec 2026',self.say('20/12/26'))
        self.assertIn('18:00',self.say("it's 6 pm"))

    def test_short_academic(self):
        self.assertIn('20 Dec 2026',self.say('OS assignment 2 20/12/26 at 6 pm'))

    def test_number_in_title(self):
        self.assertIn('Pick up 6 books',self.say('Pick up 6 books tomorrow'))

    def test_everyday_context_overrides_school_keywords(self):
        for title in ['Book lab test','Collect lab results','Prepare AI project proposal',
                      'Schedule internal review','Send client assignment brief','Update OS on laptop']:
            preview = self.say(title+' tomorrow at 10 am')
            self.assertIn(title+' | 19 Dec 2026 | 10:00',preview)
            self.assertNotIn('[subject?]',preview)
            self.say('cancel')

    def test_year_rollover_and_confirmation(self):
        preview = self.say('Renew insurance by 5 January')
        self.assertIn('05 Jan 2027',preview)
        self.assertIn('year',preview.lower())
        self.assertEqual('Nothing pending.',self.say('pending'))
        self.say('save')
        self.assertIn('Renew insurance | 05 Jan 2027',self.say('pending'))

    def test_invoice_dates(self):
        self.assertIn('Submit invoice | 28 Dec 2026',self.say('Submit invoice by 2026-12-28'))
        self.say('cancel')
        self.assertIn('Pay electricity bill | 24 Dec 2026',self.say('Pay electricity bill by 24 December'))
        self.say('cancel')
        self.assertIn('Invalid calendar',self.say('Renew permit on 31 February'))

    def test_date_reply(self):
        self.say('Call clinic')
        self.assertIn('05 Jan 2027',self.say('5 January'))
        self.say('cancel')
        self.say('Renew permit')
        self.assertIn('05 Jan 2027',self.say('2027-01-05'))

    def test_no_guessed_working_hours(self):
        reply = self.say('Send client quote by EOD')
        self.assertIn('18 Dec 2026',reply)
        self.assertIn('Which time',reply)
        self.assertIn('18:30',self.say('6:30 pm'))
