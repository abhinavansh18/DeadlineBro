import unittest
if __package__:
    from .annotate import convert
else:
    from annotate import convert


class Labels(unittest.TestCase):
    def setUp(self):
        self.text = 'Lab test A1 10:30 A2 10:30'
        self.spec = dict(spans=[['ACTIVITY',0,8],['BATCH',9,11],['START',12,17],
                                ['BATCH',18,20],['START',21,26]],
                         events=[['session',0,1,2],['session',0,3,4]])

    def test_shared_heading_and_repeated_time(self):
        result = convert(self.text,self.spec)
        self.assertEqual([row['tag'] for row in result],
                         ['B-ACTIVITY','I-ACTIVITY','B-BATCH','B-START','B-BATCH','B-START'])
        self.assertEqual([row['start'] for row in result if row['tag']=='B-START'],[12,21])

    def test_overlapping_spans(self):
        self.spec['spans'][1][1] = 4
        with self.assertRaises(ValueError):
            convert(self.text,self.spec)

    def test_partial_token(self):
        self.spec['spans'][0][2] = 6
        with self.assertRaises(ValueError):
            convert(self.text,self.spec)

    def test_invalid_link(self):
        self.spec['events'][0][-1] = 99
        with self.assertRaises(ValueError):
            convert(self.text,self.spec)

    def test_two_batches_in_one_session(self):
        self.spec['events'][0].append(3)
        with self.assertRaises(ValueError):
            convert(self.text,self.spec)

    def test_multiline_offsets_and_unlabelled_gaps(self):
        text = '\nLab\r\n\nextra 9:30'
        spec = dict(spans=[['ACTIVITY',1,4], ['START',13,17]], events=[['session',0,1]])
        rows = convert(text, spec)
        self.assertEqual([(r['text'], r['line'], r['tag']) for r in rows],
                         [('Lab',2,'B-ACTIVITY'), ('extra',4,'O'), ('9:30',4,'B-START')])
        self.assertEqual([text[r['start']:r['end']] for r in rows], ['Lab','extra','9:30'])

    def test_start_inside_token_is_rejected(self):
        self.spec['spans'][0][1] = 1
        with self.assertRaises(ValueError):
            convert(self.text, self.spec)
