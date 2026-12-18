import unittest
if __package__:
    from .crf import features, spans, extract, tokens
    from .train_crf import score
else:
    from crf import features, spans, extract, tokens
    from train_crf import score


class CrfTest(unittest.TestCase):
    def test_span_boundaries(self):
        self.assertEqual(spans(['B-START','I-START','B-END','O']),
                         {('START',0,2),('END',2,3)})
        self.assertNotIn(('DATE',0,1),spans(['I-DATE']))

    def test_no_labels_leak(self):
        row = tokens('A1 batch 9:00 am')
        original = features(row)
        for item in row:
            item.update(tag='B-BATCH',span=1)
        self.assertEqual(original,features(row))

    def test_partial_match_is_error(self):
        metrics = score([['B-START','I-START']],[['B-START','O']])
        self.assertEqual(metrics['f1'],0)

    def test_inference(self):
        class Fake:
            def tag(self,x):
                return ['B-ACTIVITY','I-ACTIVITY','O','B-BATCH']
        self.assertEqual(extract('lab test for A1',Fake()),
                         [('ACTIVITY','lab test'),('BATCH','A1')])
