from datetime import datetime, timedelta
import unittest
from bot import Bot, IST

NOW = datetime(2026,12,18,17,tzinfo=IST)


class Context(unittest.TestCase):
    def setUp(self):
        self.b = Bot(':memory:')
        self.addCleanup(self.b.db.close)

    def say(self,text):
        return self.b.reply('me',text,NOW)

    def test_today_answers_question(self):
        self.say('Call mom at 8')
        self.assertIn('18 Dec',self.say('today'))
        self.say('8 pm')
        self.say('yes')
        self.assertIn('Call mom',self.say('today'))

    def test_assignment_noon(self):
        reply = self.say('Submit DBMS assignment tomorrow at noon')
        self.assertIn('DBMS assignment | 19 Dec 2026 | 12:00', reply)
        self.assertIn('Saved', self.say('yes'))

    def test_midday_review(self):
        reply = self.say('Pick up groceries tomorrow by midday')
        self.assertIn('Review: Pick up groceries | 19 Dec 2026 | 12:00', reply)
        self.assertIn('Saved', self.say('yes'))

    def test_noon_review(self):
        reply = self.say('Send client proposal tomorrow at noon')
        self.assertIn('Review: Send client proposal | 19 Dec 2026 | 12:00', reply)
        self.assertIn('Saved', self.say('yes'))

    def test_hour_before_weekday(self):
        reply = self.say('Pay rent by 6 Saturday')
        self.assertIn('Pay rent | 19 Dec', reply)
        self.assertIn('6 AM', reply)
        self.assertIn('6 PM', reply)
        self.assertIn('18:00', self.say('PM'))

    def test_both(self):
        self.say('Finalize IA marks for DSDV today, submit Assignment 1 and 2')
        self.assertEqual(2,self.say('both').count('Saved'))
        self.assertNotIn('both',self.say('pending'))

    def test_relative(self):
        for text,day in [('Interview tmrw 3pm',19),('Meet Alex this Saturday at 4',19),
                         ('Dentist day after tomorrow at 11',20),('Recharge in 3 days',21)]:
            self.assertIn(f'{day} Dec',self.say(text))
            self.say('cancel')

    def test_followup(self):
        self.say('Meet Alex this Saturday at 4')
        self.assertIn('16:00',self.say('saturday is a date bro and 4 pm'))
        self.say('yes')
        self.assertIn('Meet Alex | 19 Dec',self.say('pending'))

    def test_hinglish(self):
        self.say('Kal assignment submit karna hai 5 baje')
        reply = self.say('DSDV')
        self.assertIn('19 Dec',reply)
        self.assertIn('5 PM',reply)

    def test_not_tasks(self):
        for text in ['Delete everything','Buy groceries yesterday','Pay rent every month on the 5th',
                     'What happens if I forget?','asdfghjkl','ok','both']:
            self.say(text)
            self.assertNotIn('Saved',self.say('save'),text)
        self.assertEqual('Nothing pending.',self.say('pending'))

    def test_new_task_mid_prompt(self):
        self.say('Call mom at 8')
        self.assertIn('25 Dec',self.say('Pay electricity bill 25/12/26'))
        self.assertIn('Saved',self.say('save'))
        self.assertNotIn('Call mom',self.say('pending'))

    def test_three(self):
        text = 'Tomorrow I have to submit my DBMS assignment by 10 am, attend a meeting at 2 pm and pick up my parcel before 6 pm.'
        preview = self.say(text)
        self.assertEqual(3,preview.count('19 Dec'))
        self.assertEqual('Nothing pending.',self.say('pending'))
        self.assertEqual(3,self.say('save all').count('Saved'))
        for time in ['10:00','14:00','18:00']:
            self.assertIn(time,self.say('pending'))

    def test_short_reminder(self):
        self.assertIn('17:30',self.say('Remind me in 30 minutes'))
        self.say('yes')
        self.assertFalse(self.b.reminders('me',NOW+timedelta(minutes=29)))
        self.assertEqual(1,len(self.b.reminders('me',NOW+timedelta(minutes=30))))
        self.assertFalse(self.b.reminders('me',NOW+timedelta(minutes=31)))

    def test_past_time_repair(self):
        at = NOW.replace(hour=23)
        def reply(text):
            return self.b.reply('me',text,at)
        reply('Call mom at 8')
        reply('today')
        self.assertIn('passed',reply('8 pm'))
        self.assertIn('20:00',reply('tomorrow'))
        reply('yes')
        self.assertIn('19 Dec',reply('pending'))

    def test_update_date_and_time(self):
        self.say('Call dentist')
        self.assertIn('18:00',self.say('tomorrow at 6 pm'))
        self.assertIn('Saved',self.say('yes'))
        self.say('edit 1 item')
        self.say('7 pm')
        self.say('yes')
        self.assertIn('19:00',self.say('pending'))

    def test_conflicting_date(self):
        self.say('Call dentist tomorrow at 6')
        self.assertNotIn('Review:',self.say('Sunday at 6 pm'))
        self.assertNotIn('Saved',self.say('yes'))

    def test_edited_day(self):
        preview = self.say('Gym tomorrow evening')
        self.assertIn('evening, exact time pending',preview)
        self.say('cancel')
        self.say('Recharge phone')
        self.assertIn('21 Dec',self.say('3 days from now'))


    def test_short_notice_still_alerts(self):
        self.say('Call dentist today at 6pm')
        self.say('yes')
        self.assertFalse(self.b.reminders('me',NOW+timedelta(minutes=59)))
        self.assertEqual(1,len(self.b.reminders('me',NOW+timedelta(hours=1))))
        self.assertFalse(self.b.reminders('me',NOW+timedelta(minutes=61)))

    def test_incomplete_command(self):
        self.say('delete')
        self.assertNotIn('Saved',self.say('save'))
