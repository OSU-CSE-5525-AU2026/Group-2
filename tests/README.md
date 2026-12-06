# Harness tests

Run from the repository root with Python 3.10+ (the project uses Python 3.12) and the existing project dependencies installed:

```sh
python -m unittest discover -s tests -v
```

No model server, API key, benchmark dataset or Cardinal allocation is required. Compiler and execution outcomes are mocked in the unit tests. Three additional smoke tests use GCC on Linux and are skipped elsewhere. Tests use temporary directories, not experiment results.

- `test_evaluate.py`: response extraction, main removal, program construction, compiler and runtime outcomes, evaluation records and real GCC smoke tests.
- `test_analyze.py`: bootstrap confidence intervals, exact McNemar p-values, filtering, task-weighted pass rates, compile rates, outcome counts, prompt comparisons and CSV export.
- `test_records.py`: JSONL persistence and record keys.
