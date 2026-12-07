import contextlib
import csv
import io
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.analyze import analyze, bootstrap_ci, compare, mcnemar_p, selected, summarize
from harness.config import Experiment
from harness.records import write_jsonl


class StatisticsTests(unittest.TestCase):
    def test_bootstrap_constant(self):
        for value in (0.0, 0.5, 1.0):
            with self.subTest(value=value):
                self.assertEqual(bootstrap_ci([value] * 4), (value, value))

    def test_bootstrap_two_values(self):
        self.assertEqual(bootstrap_ci([0.0, 1.0]), (0.0, 1.0))

    def test_bootstrap_reproducible(self):
        values = [0.0, 0.5, 1.0, 1.0]
        first = bootstrap_ci(values)
        self.assertEqual(first, bootstrap_ci(values))
        self.assertLessEqual(first[0], 0.625)
        self.assertGreaterEqual(first[1], 0.625)

    def test_mcnemar_known_values(self):
        for b, c, expected in [(0, 0, 1.0), (2, 2, 1.0), (5, 0, 0.0625),
                               (0, 5, 0.0625), (3, 1, 0.625), (10, 0, 0.001953125)]:
            with self.subTest(b=b, c=c):
                self.assertAlmostEqual(mcnemar_p(b, c), expected)


class AnalysisTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = patch('harness.config.ROOT', Path(tmp.name))
        root.start()
        self.addCleanup(root.stop)
        self.exp = Experiment('unit', ['m'], ['zero_shot', 'structured'], ['O0'], None, 2)
        self.evals = []
        self.gens = []

    def add(self, task, status, sample=0, prompt='zero_shot', model='m', opt='O0',
            latency=2, tokens_in=10, tokens_out=5, truncated=False):
        key = dict(model=model, prompt=prompt, opt=opt, task_id=task, sample=sample)
        self.evals.append(dict(**key, status=status, passed=status == 'passed',
                               compiled=status not in ('compile_error', 'no_code')))
        self.gens.append(dict(**key, latency_s=latency, input_tokens=tokens_in,
                              output_tokens=tokens_out,
                              calls=[{'finish_reason': 'length' if truncated else 'stop'}]))

    def save(self):
        write_jsonl(self.exp.results_dir / 'evals.jsonl', self.evals)
        write_jsonl(self.exp.results_dir / 'generations.jsonl', self.gens)

    def test_filtering(self):
        self.exp.tasks = [1]
        self.add(1, 'passed')
        self.add(2, 'passed')
        self.add(1, 'passed', model='other')
        self.add(1, 'passed', prompt='other')
        self.add(1, 'passed', opt='O2')
        self.add(1, 'passed', sample=2)
        self.save()
        self.assertEqual(selected(self.exp), [self.evals[0]])

    def test_summary_rates_and_counts(self):
        # Unequal samples per task: task means are 1/2 and 1, not 2/3.
        self.add(1, 'passed', latency=1)
        self.add(1, 'compile_error', sample=1, latency=2, truncated=True)
        self.add(2, 'passed', latency=3)
        self.save()
        row, = summarize(self.exp)
        self.assertEqual(row['tasks'], 2)
        self.assertEqual(row['samples'], 3)
        self.assertEqual(row['pass_rate'], 0.75)
        self.assertEqual(row['compile_rate'], 0.6667)
        self.assertEqual((row['ci_low'], row['ci_high']), (0.5, 1.0))
        self.assertEqual(row['n_passed'], 2)
        self.assertEqual(row['n_compile_error'], 1)
        self.assertEqual(row['n_test_fail'], 0)
        self.assertEqual(row['truncated'], 1)
        self.assertEqual(row['avg_latency_s'], 2.0)
        self.assertEqual(row['input_tokens'], 30)
        self.assertEqual(row['output_tokens'], 15)

    def test_summary_groups_and_sort_order(self):
        self.exp.models = ['b', 'a']
        self.exp.opt = ['O2', 'O0']
        for model, prompt, opt in [('a', 'structured', 'O2'), ('a', 'structured', 'O0'),
                                   ('b', 'structured', 'O0'), ('b', 'zero_shot', 'O0')]:
            self.add(1, 'passed', model=model, prompt=prompt, opt=opt)
        self.save()
        self.assertEqual([(r['model'], r['prompt'], r['opt']) for r in summarize(self.exp)],
                         [('b', 'zero_shot', 'O0'), ('b', 'structured', 'O0'),
                          ('a', 'structured', 'O0'), ('a', 'structured', 'O2')])

    def test_summary_counts_all_outcomes(self):
        statuses = ['passed', 'test_fail', 'runtime_error', 'timeout', 'compile_error', 'no_code']
        for task, status in enumerate(statuses):
            self.add(task, status)
        self.save()
        row, = summarize(self.exp)
        self.assertEqual(row['compile_rate'], 0.6667)
        self.assertEqual(row['pass_rate'], 0.1667)
        for status in statuses:
            self.assertEqual(row['n_' + status], 1)

    def test_compare_only_matches_sample_zero(self):
        for task in range(1, 6):
            self.add(task, 'test_fail')
            self.add(task, 'passed', prompt='structured')
        self.add(6, 'passed')  # unmatched baseline task
        self.add(7, 'passed', prompt='structured')  # unmatched alternative task
        self.add(1, 'passed', sample=1)
        self.add(1, 'test_fail', sample=1, prompt='structured')
        self.save()
        row, = compare(self.exp, 'zero_shot')
        self.assertEqual(row, dict(model='m', opt='O0', prompt='structured', vs='zero_shot',
                                   tasks=5, gained=5, lost=0, p_value=0.0625))

    def test_compare_counts_gains_and_losses(self):
        for task, (baseline, alternative) in enumerate([('passed', 'test_fail'),
                                                        ('test_fail', 'passed'),
                                                        ('passed', 'passed'),
                                                        ('test_fail', 'test_fail')]):
            self.add(task, baseline)
            self.add(task, alternative, prompt='structured')
        self.save()
        row, = compare(self.exp, 'zero_shot')
        self.assertEqual((row['tasks'], row['gained'], row['lost'], row['p_value']), (4, 1, 1, 1.0))

    def test_compare_without_shared_tasks(self):
        self.add(1, 'passed')
        self.add(2, 'passed', prompt='structured')
        self.save()
        self.assertEqual(compare(self.exp, 'zero_shot'), [])

    def test_missing_evaluations(self):
        with self.assertRaisesRegex(SystemExit, 'no evals'):
            summarize(self.exp)

    def test_analyze_writes_csv(self):
        self.add(1, 'test_fail')
        self.add(1, 'passed', prompt='structured')
        self.save()
        with contextlib.redirect_stdout(io.StringIO()):
            analyze(self.exp)
        with (self.exp.results_dir / 'summary.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual([float(r['pass_rate']) for r in rows], [0.0, 1.0])
        with (self.exp.results_dir / 'comparisons.csv').open(newline='') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['gained'], '1')


if __name__ == '__main__':
    unittest.main()
