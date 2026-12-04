# Results

HumanEval-Decompile, x86-64 assembly compiled with gcc `-O1`, 164 tasks, one answer per task and prompt.
An answer passes when its C compiles and passes the task's tests.

| Prompt | Muse Glimmer 30B | Gemma 4 31B |
|---|---|---|
| zero_shot | **39.0%** (31.9–46.7) | 18.9% (13.6–25.6) |
| two_shot | **37.8%** (30.7–45.4) | 18.9% (13.6–25.6) |
| structured | **40.2%** (33.0–47.9) | 25.6% (19.5–32.8) |
| self_review | **39.6%** (32.5–47.3) | 18.3% (13.1–24.9) |
| All prompts | **39.2%** (35.5–43.0) | 20.4% (17.5–23.7) |

Pass rate, with the 95% confidence interval in brackets.

Qwen3.8 27B will be added when its run finishes.

## The two runs are not set up the same way

| | Muse Glimmer 30B | Gemma 4 31B |
|---|---|---|
| Thinking | On | **Off** (the profile's default) |
| Thinking budget | 48k tokens, then the model is told to answer | None |
| Max output tokens | 57,344 | 65,536 |
| Sampling | temperature 1.0, top_p 0.95, top_k 64 | temperature 0 |
| Average output per answer | 24,348 tokens, 9.7 min | 1,232 tokens, 2.1 min |
| Answers cut off before finishing | 0 | 2 |

Gemma answered without reasoning first, so its numbers measure a different setup from Muse.
Rerun Gemma with thinking on and the same 48k budget to compare the two models fairly.
Both runs used the same four prompts (identical prompt versions) and the same grader.

## What the numbers say

- Muse passes about twice as many tasks as Gemma, and the gap holds for every prompt.
- Muse barely changes with the prompt (37.8% to 40.2%). Its intervals overlap, so no prompt is clearly better for it.
- Gemma does best with `structured` (25.6%), the only prompt that makes it reason step by step before answering. That fits with thinking being off.
- Almost every Muse answer compiles (98.3%). Its failures are wrong behaviour, not broken code.
- Gemma fails to compile 11% of the time and crashes on 8% of answers.
- Muse rarely needed the thinking budget: only 2 of 820 requests reached 48k, both in `self_review`.

## Thinking budget

The server stops the model's reasoning at 48k tokens and inserts
"I should now provide my best answer based on the reasoning so far." before the end-of-thinking marker,
so the model writes its answer instead of running out of tokens.
`max_tokens` leaves another 8k for that answer. This is vLLM 0.34's `thinking_token_budget`,
the method described in the Qwen3 Technical Report (arXiv 2505.09388, section 4.3).

## Files

- `summary.csv`: both models, one row per prompt plus an `all` row.
- `<model>/summary.csv`: the same rows for one model.
- `<model>/per_task.csv`: one row per task and prompt: result, whether it hit the thinking budget, whether it was cut off,
  requests made (`self_review` makes two), output tokens and minutes.
- `<model>/answers.jsonl`: the graded C code for every answer, with the grader's status and error.
- `<model>/run-config.json`: the exact model, server and sampling settings of the run.
- `old/`: an October test run of gpt-oss-120b at `-O0`, not part of these results.

### Columns in `summary.csv`

| Column | Meaning |
|---|---|
| `pass_rate`, `pass_rate_95ci` | Share of tasks passed, with a Wilson 95% interval |
| `compile_rate` | Share of answers that compiled |
| `test_fail` | Compiled, ran, gave a wrong result |
| `runtime_error` | Crashed (for example a segfault or failed assert) |
| `timeout` | Ran too long |
| `compile_error` | Did not compile |
| `no_code` | No ```c block in the answer |
| `cut_off` | Hit `max_tokens` before finishing |
| `hit_thinking_budget` | Reasoning was stopped at 48k tokens |
| `pass_rate_when_budget_hit`, `pass_rate_otherwise` | Pass rate split by whether the budget was hit |
| `avg_output_tokens`, `avg_minutes` | Per answer, reasoning included |

Source runs on OSC, in `/fs/ess/PAS3239/group2/Group-2/results/`: `bench-muse-glimmer-30b-fp8-budget48k` and
`full-gemma-4-31b-fp8-O1-64k-1b26b3c`.
