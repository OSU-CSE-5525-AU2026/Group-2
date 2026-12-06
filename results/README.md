# Results

HumanEval-Decompile, x86-64 assembly compiled with gcc `-O1`, 164 tasks, one answer per task and prompt.
An answer passes when its C compiles and passes the task's tests.

| Prompt | Qwen3.8 27B | Muse Glimmer 30B | Qwen3.6 35B-A3B | Gemma 4 31B |
|---|---|---|---|---|
| zero_shot | **51.8%** (44.2–59.3) | 39.0% (31.9–46.7) | 21.3% (15.8–28.2) | 29.3% (22.8–36.6) |
| two_shot | **56.7%** (49.1–64.1) | 37.8% (30.7–45.4) | 23.8% (17.9–30.8) | 36.0% (29.0–43.6) |
| structured | **56.7%** (49.1–64.1) | 40.2% (33.0–47.9) | 22.0% (16.3–28.9) | 29.9% (23.4–37.3) |
| self_review | **61.0%** (53.3–68.1) | 39.6% (32.5–47.3) | 24.4% (18.5–31.5) | 33.5% (26.8–41.1) |
| All prompts | **56.6%** (52.7–60.3) | 39.2% (35.5–43.0) | 22.9% (19.8–26.2) | 32.2% (28.7–35.8) |

Pass rate, with the 95% confidence interval in brackets.

## How each model was run

| | Qwen3.8 27B | Muse Glimmer 30B | Qwen3.6 35B-A3B | Gemma 4 31B |
|---|---|---|---|---|
| Thinking | On | On | On | On |
| Thinking budget | 48k tokens | 48k tokens | 48k tokens | 48k tokens |
| Max output tokens | 57,344 | 57,344 | 57,344 | 57,344 |
| Sampling | temperature 1.0, top_p 0.95, top_k 20 | temperature 1.0, top_p 0.95, top_k 64 | temperature 0.6, top_p 0.95, top_k 20 | temperature 1.0, top_p 0.95, top_k 64 |
| Answers that hit the budget | 346 of 656 (53%) | 2 of 656 | 86 of 656 (13%) | 0 |
| Answers cut off before finishing | 0 | 0 | 2 | 0 |
| Average output per answer | 50,885 tokens, 27.0 min | 24,348 tokens, 9.7 min | 20,283 tokens, 7.1 min | 11,139 tokens, 3.5 min |

All four models ran the same way, each with its model card's thinking-mode sampling, so they compare directly.
Qwen3.6's card has two thinking presets; these runs use the one for precise coding tasks
(the general preset is temperature 1.0 with presence_penalty 1.5).
All four runs used the same four prompts (identical prompt versions) and the same grader.

## What the numbers say

- Qwen3.8 is the strongest model on every prompt, 17 points ahead of Muse overall. Their intervals don't overlap.
- Qwen3.6 is far behind Qwen3.8 (22.9% against 56.6%), even with thinking on. It is a mixture-of-experts model
  that uses about 3B parameters per token, against 27B for Qwen3.8, and it thinks less than half as long.
- Qwen3.8 is the only model that gains from a prompt: `self_review` beats `zero_shot` (61.0% against 51.8%;
  28 tasks gained, 13 lost, McNemar p = 0.03). No other prompt beats `zero_shot` significantly for any model.
- Muse barely changes with the prompt (37.8% to 40.2%), and neither does Qwen3.6 (21.3% to 24.4%).
- Gemma thinks briefly (about 9k tokens per request) and never reaches the budget.
- Gemma is third overall (32.2%), ahead of Qwen3.6 and behind Muse. Its best prompt is `two_shot` (36.0%; 22 tasks gained,
  11 lost against `zero_shot`, McNemar p = 0.08), not significant. An earlier run with thinking off scored 20.4%,
  so thinking adds about 12 points (that run is in `old/`).
- Qwen3.8 thinks far longer than the others. Half its answers reach the 48k budget. Those pass 37.3% of the time,
  against 78.1% for answers that finish thinking on their own.
- Qwen3.6's 2 cut-off answers hit the thinking budget, then kept reasoning inside C comments in the answer
  until the remaining 8k tokens ran out.
- 20 Qwen3.8 `structured` answers were rerun: the first attempt was aborted when a server shut down at an hourly
  handoff, and the harness saved the empty replies. The harness now resends aborted requests, and every answer
  in these results ended normally or was cut off as listed above.
- Almost every Muse answer compiles (98.3%), so its failures are wrong behaviour, not broken code.
  Gemma fails to compile 8.5% of the time and crashes on 4.4% of answers.

## Thinking budget

The server stops the model's reasoning at 48k tokens and inserts
"I should now provide my best answer based on the reasoning so far." before the end-of-thinking marker,
so the model writes its answer instead of running out of tokens.
`max_tokens` leaves another 8k for that answer. This is vLLM 0.34's `thinking_token_budget`,
the method described in the Qwen3 Technical Report (arXiv 2505.09388, section 4.3).
Without it, Qwen3.8 left 88% of answers unfinished at a 32k cap and 22% at 64k.

## Files

- `summary.csv`: all models, one row per prompt plus an `all` row.
- `<model>/summary.csv`: the same rows for one model.
- `<model>/per_task.csv`: one row per task and prompt: result, whether it hit the thinking budget, whether it was cut off,
  requests made (`self_review` makes two), output tokens and minutes.
- `<model>/answers.jsonl`: the graded C code for every answer, with the grader's status and error.
- `<model>/run-config.json`: the exact model, server and sampling settings of the run.
- `figures/`: charts of these results as PNG and PDF, drawn by `plots.py` (needs matplotlib).
  `pass_rate` is the table above, `outcomes` splits every answer by result, `prompt_effect` counts tasks each prompt gained
  and lost against `zero_shot`, `thinking_length` shows pass rate by output length (`self_review` left out, since it makes two requests),
  and `task_overlap` counts tasks by how many models solve them with at least one prompt.
- `old/`: an October test run of gpt-oss-120b at `-O0`, and `gemma-4-31b-fp8-thinking-off`, an earlier Gemma run with thinking off
  and temperature 0 (from `full-gemma-4-31b-fp8-O1-64k-1b26b3c`). Neither is part of these results.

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

Source runs on OSC, in `/fs/ess/PAS3239/group2/Group-2/results/`: `bench-qwen3.8-27b-fp8-budget48k`,
`bench-muse-glimmer-30b-fp8-budget48k`, `bench-qwen3.6-35b-fp8-budget48k` and `bench-gemma-4-31b-fp8-budget48k`.
