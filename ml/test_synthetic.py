import re
import unittest
from collections import Counter, defaultdict

if __package__:
    from .annotate import LABELS, convert
    from .synthetic import generate
else:
    from annotate import LABELS, convert
    from synthetic import generate


class SyntheticTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(generate())

    def test_counts_repeatability(self):
        self.assertEqual(Counter(r['split'] for r in self.rows),
                         dict(train=1600, validation=200, test=200))
        self.assertEqual(self.rows, list(generate()))
        self.assertEqual(len({r['id'] for r in self.rows}), 2000)

    def test_splits(self):
        texts = set()
        owners = defaultdict(set)
        for row in self.rows:
            normalized = re.sub(r'[\W_]+',' ',row['text'].lower()).strip()
            self.assertNotIn(normalized,texts)
            texts.add(normalized)
            owners[row['template']].add(row['split'])
        self.assertTrue(all(len(parts)==1 for parts in owners.values()))

    def test_labels_and_coverage(self):
        coverage = defaultdict(set)
        for row in self.rows:
            self.assertEqual(row['tokens'],convert(row['text'],row))
            coverage[row['split']].update(s[0] for s in row['spans'])
        for labels in coverage.values():
            self.assertEqual(labels,LABELS)

    def test_undated_tasks_and_roles(self):
        roles = defaultdict(set)
        for row in self.rows:
            for role,*refs in row['events']:
                roles[row['split']].add(role)
                kinds = {row['spans'][i][0] for i in refs}
                if role=='deadline':
                    self.assertIn('DATE',kinds)
        for covered in roles.values():
            self.assertEqual(covered,{'task','deadline','session','context','change','alternative'})

    def test_schedule_links(self):
        schedules = [r for r in self.rows if r['family']=='schedule']
        self.assertTrue(schedules)
        for row in schedules:
            pairs = set()
            for role,*refs in row['events']:
                self.assertEqual(role,'session')
                parts = {kind:row['text'][a:b] for kind,a,b in (row['spans'][i] for i in refs)}
                pairs.add((parts['ACTIVITY'],parts['BATCH']))
                self.assertIn('START',parts)
                self.assertIn('END',parts)
                first,last = [(row['spans'][i][1]) for i in refs if row['spans'][i][0] in ('START','END')]
                self.assertNotIn('\n',row['text'][first:last])
            self.assertEqual(len(pairs),4)
