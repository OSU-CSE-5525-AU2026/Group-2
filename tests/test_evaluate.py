import contextlib
import io
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from harness.config import Experiment
from harness.data import Task
from harness.evaluate import build_program, check, evaluate, extract_code, strip_main
from harness.records import read_jsonl, write_jsonl


GOOD = 'int func0(int x) { return x + 1; }'
TASK = Task(1, 'O0', '', '#include <stdlib.h>\n' + GOOD,
            '#include <assert.h>\nint main(void) { assert(func0(2) == 3); return 0; }')


def completed(returncode=0, stderr=''):
    return subprocess.CompletedProcess([], returncode, stdout='', stderr=stderr)


class ExtractionTests(unittest.TestCase):
    def test_supported_fence_labels(self):
        for label in ('c', 'C', 'cpp', 'c++', ''):
            with self.subTest(label=label):
                self.assertEqual(extract_code(f'Explanation\n```{label}\n{GOOD}\n```'), GOOD + '\n')

    def test_last_block_is_used(self):
        self.assertEqual(extract_code('```c\nwrong\n```\nRevised:\n```c\n' + GOOD + '\n```'), GOOD + '\n')

    def test_missing_or_unsupported_block(self):
        for text in ('', GOOD, '```python\nprint(1)\n```', '```c\n' + GOOD):
            with self.subTest(text=text):
                self.assertIsNone(extract_code(text))

    def test_strip_main_with_nested_braces(self):
        helper = 'int helper(void) { return 2; }'
        code = GOOD + '\nint main(void) { if (1) { return 0; } }\n' + helper
        self.assertEqual(strip_main(code), GOOD + '\n\n' + helper)

    def test_preserve_code_without_main(self):
        self.assertEqual(strip_main(GOOD), GOOD)

    def test_extract_removes_main(self):
        result = extract_code('```c\n' + GOOD + '\nvoid main() { }\n```')
        self.assertEqual(result.strip(), GOOD)

    def test_build_program_uses_candidate_and_original_tests(self):
        candidate = 'int func0(int x) { return x; }'
        program = build_program(TASK, candidate)
        self.assertEqual(program, '#include <stdlib.h>\n#include <assert.h>\n' + candidate + '\nint main(void) { assert(func0(2) == 3); return 0; }')
        self.assertNotIn(GOOD, program)


class EvaluationTests(unittest.TestCase):
    @patch('harness.evaluate.subprocess.run')
    def test_no_code_does_not_invoke_compiler(self, run):
        self.assertEqual(check(TASK, None), ('no_code', ''))
        run.assert_not_called()

    @patch('harness.evaluate.subprocess.run')
    def test_compile_error_stops_evaluation(self, run):
        run.return_value = completed(1, 'x' * 1200)
        self.assertEqual(check(TASK, GOOD), ('compile_error', 'x' * 1000))
        self.assertEqual(run.call_count, 1)

    @patch('harness.evaluate.subprocess.run')
    def test_compile_timeout(self, run):
        run.side_effect = subprocess.TimeoutExpired('gcc', 30)
        self.assertEqual(check(TASK, GOOD), ('compile_error', 'compile timeout'))
        self.assertEqual(run.call_count, 1)

    @patch('harness.evaluate.subprocess.run')
    def test_successful_execution(self, run):
        def compile_or_run(args, **kwargs):
            if args[0] == 'gcc':
                self.assertIn(GOOD, Path(args[1]).read_text())
                self.assertEqual(kwargs['timeout'], 30)
            else:
                self.assertEqual(kwargs['timeout'], 10)
                self.assertTrue(callable(kwargs['preexec_fn']))
            return completed()
        run.side_effect = compile_or_run
        self.assertEqual(check(TASK, GOOD), ('passed', ''))
        self.assertEqual(run.call_count, 2)

    @patch('harness.evaluate.subprocess.run')
    def test_assertion_failure(self, run):
        run.side_effect = [completed(), completed(-6, 'Assertion failed')]
        self.assertEqual(check(TASK, GOOD), ('test_fail', 'Assertion failed'))

    @patch('harness.evaluate.subprocess.run')
    def test_runtime_error(self, run):
        run.side_effect = [completed(), completed(-11, 'segmentation fault')]
        self.assertEqual(check(TASK, GOOD), ('runtime_error', 'segmentation fault'))

    @patch('harness.evaluate.subprocess.run')
    def test_runtime_error_without_stderr(self, run):
        run.side_effect = [completed(), completed(2)]
        self.assertEqual(check(TASK, GOOD), ('runtime_error', 'exit 2'))

    @patch('harness.evaluate.subprocess.run')
    def test_run_timeout(self, run):
        run.side_effect = [completed(), subprocess.TimeoutExpired('prog', 10)]
        self.assertEqual(check(TASK, GOOD), ('timeout', ''))

    def test_evaluate_writes_status_and_flags(self):
        cases = ['passed', 'test_fail', 'runtime_error', 'timeout', 'compile_error', 'no_code']
        with tempfile.TemporaryDirectory() as tmp, patch('harness.config.ROOT', Path(tmp)):
            exp = Experiment('unit', ['model'], ['zero_shot'], ['O0'], None, len(cases))
            generations = [dict(model='model', prompt='zero_shot', opt='O0', task_id=i, sample=0,
                                output='```c\n' + GOOD + '\n```' if s != 'no_code' else 'no answer')
                           for i, s in enumerate(cases)]
            # Distinct task IDs keep mocked results independent of thread order.
            write_jsonl(exp.results_dir / 'generations.jsonl', generations)
            tasks = [Task(i, TASK.opt, TASK.asm, TASK.c_func, TASK.c_test) for i in range(len(cases))]
            with patch('harness.evaluate.load_tasks', return_value=tasks), \
                 patch('harness.evaluate.gcc_version', return_value='gcc test'), \
                 patch('harness.evaluate.check', side_effect=lambda t, c: (cases[t.task_id], '')), \
                 contextlib.redirect_stdout(io.StringIO()):
                rows = evaluate(exp)
            self.assertEqual(rows, read_jsonl(exp.results_dir / 'evals.jsonl'))
            self.assertEqual([r['status'] for r in rows], cases)
            self.assertEqual([r['compiled'] for r in rows], [True, True, True, True, False, False])
            self.assertEqual([r['passed'] for r in rows], [True, False, False, False, False, False])
            self.assertEqual(rows[0]['code'].strip(), GOOD)
            self.assertIsNone(rows[-1]['code'])
            self.assertEqual(rows[0]['gcc'], 'gcc test')
            self.assertEqual([r['task_id'] for r in rows], list(range(len(cases))))

    def test_evaluate_requires_generations(self):
        with tempfile.TemporaryDirectory() as tmp, patch('harness.config.ROOT', Path(tmp)):
            exp = Experiment('empty', ['model'], ['zero_shot'], ['O0'], None, 1)
            with self.assertRaisesRegex(SystemExit, 'no generations'):
                evaluate(exp)


@unittest.skipUnless(sys.platform.startswith('linux') and shutil.which('gcc'), 'requires Linux and GCC')
class GCCSmokeTests(unittest.TestCase):
    def test_correct_candidate_passes(self):
        self.assertEqual(check(TASK, GOOD), ('passed', ''))

    def test_wrong_candidate_fails_assertion(self):
        with patch.dict('os.environ', {'LC_ALL': 'C'}):
            status, error = check(TASK, 'int func0(int x) { return x; }')
        self.assertEqual(status, 'test_fail')
        self.assertIn('Assertion', error)

    def test_invalid_candidate_fails_compilation(self):
        status, error = check(TASK, 'this is invalid C;')
        self.assertEqual(status, 'compile_error')
        self.assertTrue(error)


if __name__ == '__main__':
    unittest.main()
