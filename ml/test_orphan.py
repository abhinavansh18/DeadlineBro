import unittest
from unittest.mock import Mock

from ml.crf import extract


class PredictionAlignment(unittest.TestCase):
    def test_orphan_continuation_does_not_hide_valid_span(self):
        tagger = Mock()
        tagger.tag.return_value = ["I-START", "B-ACTIVITY", "I-ACTIVITY"]
        self.assertEqual(extract("at lab test", tagger), [("ACTIVITY", "lab test")])

    def test_prediction_count_must_match_tokens(self):
        tagger = Mock()
        for tags in ([], ["O", "O"]):
            with self.subTest(tags=tags):
                tagger.tag.return_value = tags
                with self.assertRaisesRegex(ValueError, "prediction length"):
                    extract("class", tagger)
