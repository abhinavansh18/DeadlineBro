import unittest
from unittest.mock import patch
from challenge import check_examples, play, report


class ChallengeTests(unittest.TestCase):
    def test_five_examples(self):
        results = check_examples()
        self.assertEqual(5,len(results))
        self.assertTrue(all(passed for _,passed,_ in results))
        self.assertIn('5/5',report(results,'skip'))

    def test_feedback_is_separate_from_private_conversation(self):
        replies = iter(['Collect PRIVATE_TOKEN tomorrow at 5pm','yes','pending','/finish','2'])
        with patch('builtins.input',side_effect=lambda _:next(replies)), patch('builtins.print'):
            output = play()
        self.assertNotIn('PRIVATE_TOKEN',output)
        self.assertIn('Date or time',output)

    def test_error_is_counted_without_path(self):
        with patch('challenge.Bot.reply',side_effect=ValueError('PRIVATE_PATH')):
            output = report(check_examples(),'skip')
        self.assertIn('0/5',output)
        self.assertNotIn('PRIVATE_PATH',output)
