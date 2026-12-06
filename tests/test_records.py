import tempfile
import unittest
from pathlib import Path

from harness.records import key, read_jsonl, write_jsonl


class RecordTests(unittest.TestCase):
    def test_key_uses_all_five_fields(self):
        record = dict(sample=2, task_id=4, opt='O2', prompt='structured', model='m', passed=True)
        self.assertEqual(key(record), ('m', 'structured', 'O2', 4, 2))

    def test_round_trip_and_create_parent(self):
        records = [{'task_id': 1, 'output': 'line 1\nline 2'}, {'passed': True, 'code': None}]
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'nested' / 'records.jsonl'
            write_jsonl(path, records)
            self.assertEqual(read_jsonl(path), records)
            self.assertEqual(len(path.read_text().splitlines()), 2)
            write_jsonl(path, [])
            self.assertEqual(read_jsonl(path), [])

    def test_missing_file_returns_empty_list(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.assertEqual(read_jsonl(Path(tmp) / 'missing.jsonl'), [])

    def test_blank_lines_are_ignored(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'records.jsonl'
            path.write_text('\n{"task_id": 1}\n  \n{"task_id": 2}\n')
            self.assertEqual(read_jsonl(path), [{'task_id': 1}, {'task_id': 2}])


if __name__ == '__main__':
    unittest.main()
