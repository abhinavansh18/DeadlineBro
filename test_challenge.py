import unittest
from unittest.mock import patch
from challenge import check_examples, play, report


class ChallengeTests(unittest.TestCase):
    def test_eight_examples(self):
        results = check_examples()
        self.assertEqual(8,len(results))
        self.assertTrue(all(passed for _,passed,_ in results))
        self.assertIn('8/8',report(results,'skip'))

    def test_feedback_is_separate_from_private_conversation(self):
        replies = iter(['Collect PRIVATE_TOKEN tomorrow at 5pm','yes','pending','/finish','2'])
        with patch('builtins.input',side_effect=lambda _:next(replies)), patch('builtins.print'):
            output = play()
        self.assertNotIn('PRIVATE_TOKEN',output)
        self.assertIn('Date or time',output)

    def test_error_is_counted_without_path(self):
        with patch('challenge.Bot.reply',side_effect=ValueError('PRIVATE_PATH')):
            output = report(check_examples(),'skip')
        self.assertIn('0/8',output)
        self.assertNotIn('PRIVATE_PATH',output)
    def test_challenge_reminder(self):
        replies = iter(['Remind me in 5 minutes to stretch','yes','/advance 5','/finish','1'])
        with patch('builtins.input',side_effect=lambda _:next(replies)), patch('builtins.print') as output:
            play()
        self.assertTrue(any('Due now: stretch' in str(call) and 'Bro >' in str(call)
                            for call in output.call_args_list))
