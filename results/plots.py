import csv
import math
from collections import Counter
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).parent
OUT = ROOT / "figures"
PROMPTS = ["zero_shot", "two_shot", "structured", "self_review"]
MODELS = {
    "qwen3.8-27b-fp8": "Qwen3.8 27B",
    "muse-glimmer-30b-fp8": "Muse Glimmer 30B",
    "qwen3.6-35b-fp8": "Qwen3.6 35B-A3B",
    "gemma-4-31b-fp8": "Gemma 4 31B",
}
SERIES = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#6a4ce2"]
OUTCOMES = [
    ("passed", "Passed"),
    ("test_fail", "Wrong result"),
    ("runtime_error", "Crashed"),
    ("timeout", "Timed out"),
    ("compile_error", "Did not compile"),
    ("no_code", "No code"),
]
TEXT, MUTED, GRID = "#191919", "#666666", "#e6e6e6"

plt.rcParams.update({
    "font.size": 10,
    "axes.edgecolor": MUTED,
    "axes.labelcolor": TEXT,
    "axes.titlesize": 11,
    "axes.titleweight": "bold",
    "axes.spines.top": False,
    "axes.spines.right": False,
    "xtick.color": MUTED,
    "ytick.color": MUTED,
    "legend.frameon": False,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def load(model):
    with open(ROOT / model / "per_task.csv") as f:
        return {(r["prompt"], r["task_id"]): r["result"] for r in csv.DictReader(f)}


def load_rows(model):
    with open(ROOT / model / "per_task.csv") as f:
        return list(csv.DictReader(f))


def wilson(k, n, z=1.96):
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h


def mcnemar(b, c):
    n = b + c
    if n == 0:
        return 1.0
    tail = sum(math.comb(n, i) for i in range(min(b, c) + 1)) / 2 ** n
    return min(1.0, 2 * tail)


def save(fig, name):
    OUT.mkdir(exist_ok=True)
    for ext in ("png", "pdf"):
        fig.savefig(OUT / f"{name}.{ext}")
    plt.close(fig)


def pass_rates(results):
    fig, ax = plt.subplots(figsize=(9, 4.2))
    groups = PROMPTS + ["all"]
    width = 0.8 / len(MODELS)
    for i, (model, label) in enumerate(MODELS.items()):
        rows = results[model]
        xs, ys, lo, hi = [], [], [], []
        for g, prompt in enumerate(groups):
            vals = [v == "passed" for (p, _), v in rows.items() if prompt in ("all", p)]
            k, n = sum(vals), len(vals)
            a, b = wilson(k, n)
            xs.append(g + (i - (len(MODELS) - 1) / 2) * width + (0.3 if prompt == "all" else 0))
            ys.append(100 * k / n)
            lo.append(100 * (k / n - a))
            hi.append(100 * (b - k / n))
        ax.bar(xs, ys, width * 0.9, color=SERIES[i], label=label, zorder=2)
        ax.errorbar(xs, ys, yerr=[lo, hi], fmt="none", ecolor=TEXT, elinewidth=1, capsize=2, zorder=3)
        ax.text(xs[-1], ys[-1] + hi[-1] + 1.5, f"{ys[-1]:.1f}", ha="center", fontsize=8, color=TEXT)
    ax.axvline(len(PROMPTS) - 0.5 + 0.15, color=GRID, lw=1)
    ax.set_xticks([g + (0.3 if g == len(PROMPTS) else 0) for g in range(len(groups))])
    ax.set_xticklabels(PROMPTS + ["All prompts"])
    ax.set_ylabel("Pass rate (%)")
    ax.set_ylim(0, 80)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_title("Pass rate", loc="left")
    ax.legend(ncol=len(MODELS), loc="upper left", bbox_to_anchor=(0, -0.1))
    save(fig, "pass_rate")


def outcomes(results):
    fig, ax = plt.subplots(figsize=(9, 3.2))
    labels = list(MODELS.values())[::-1]
    left = [0.0] * len(labels)
    for j, (key, name) in enumerate(OUTCOMES):
        widths = []
        for model in list(MODELS)[::-1]:
            counts = Counter(results[model].values())
            widths.append(100 * counts[key] / sum(counts.values()))
        ax.barh(labels, widths, left=left, color=SERIES[j], edgecolor="white", linewidth=1.5, label=name, height=0.6)
        for y, (l, w) in enumerate(zip(left, widths)):
            if w >= 5:
                ax.text(l + w / 2, y, f"{w:.0f}%", ha="center", va="center", fontsize=8, color=TEXT)
        left = [l + w for l, w in zip(left, widths)]
    ax.set_xlim(0, 100)
    ax.set_xlabel("Answers (%)")
    ax.spines["left"].set_visible(False)
    ax.tick_params(axis="y", length=0)
    ax.set_title("Answer outcomes", loc="left")
    ax.legend(ncol=len(OUTCOMES), loc="upper left", bbox_to_anchor=(0, -0.22), fontsize=9)
    save(fig, "outcomes")


def prompt_effect(results):
    others = PROMPTS[1:]
    fig, axes = plt.subplots(1, len(MODELS), figsize=(10, 3.8), sharey=True, layout="constrained")
    for ax, (model, label) in zip(axes, MODELS.items()):
        rows = results[model]
        tasks = {t for _, t in rows}
        gained, lost = [], []
        for prompt in others:
            g = sum(rows[(prompt, t)] == "passed" and rows[("zero_shot", t)] != "passed" for t in tasks)
            l = sum(rows[(prompt, t)] != "passed" and rows[("zero_shot", t)] == "passed" for t in tasks)
            gained.append(g)
            lost.append(l)
        xs = range(len(others))
        ax.bar(xs, gained, 0.6, color="#3d3d3d", label="Tasks gained", zorder=2)
        ax.bar(xs, [-l for l in lost], 0.6, color="#bdbdbd", label="Tasks lost", zorder=2)
        ax.axhline(0, color=MUTED, lw=1)
        for x, g, l in zip(xs, gained, lost):
            p = mcnemar(g, l)
            ax.text(x, g + 1, f"p={p:.2f}", ha="center", fontsize=8, color=TEXT, fontweight="bold" if p < 0.05 else "normal")
        ax.set_xticks(list(xs))
        ax.set_xticklabels([o.replace("_", "\n") for o in others], fontsize=9)
        ax.set_title(label, fontsize=10)
        ax.yaxis.grid(True, color=GRID, zorder=0)
    axes[0].set_ylabel("Tasks")
    axes[0].set_ylim(-25, 35)
    fig.suptitle("Change vs. zero_shot", x=0.01, ha="left", fontweight="bold", fontsize=11)
    fig.legend(*axes[0].get_legend_handles_labels(), loc="outside lower left", ncol=2)
    save(fig, "prompt_effect")


def thinking_length(models):
    edges = [0, 4, 8, 16, 24, 32, 40, 48]
    labels = [f"{a}-{b}k" for a, b in zip(edges, edges[1:])] + ["Hit budget"]
    fig, ax = plt.subplots(figsize=(9, 4.2))
    for i, (model, label) in enumerate(MODELS.items()):
        bins = [[] for _ in labels]
        for r in models[model]:
            if r["prompt"] == "self_review":
                continue
            if r["hit_thinking_budget"] == "True":
                b = len(labels) - 1
            else:
                b = min(sum(int(r["output_tokens"]) >= 1000 * e for e in edges[1:]), len(labels) - 2)
            bins[b].append(r["result"] == "passed")
        xs = list(range(len(labels)))
        ys = [100 * sum(v) / len(v) if len(v) >= 10 else float("nan") for v in bins]
        ax.plot(xs, ys, color=SERIES[i], lw=2, marker="o", ms=7, mec="white", mew=1.5, label=label, zorder=3)
    ax.set_xticks(range(len(labels)))
    ax.set_xticklabels(labels)
    ax.set_xlabel("Output tokens per answer")
    ax.set_ylabel("Pass rate (%)")
    ax.set_ylim(0, 100)
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_title("Pass rate by thinking length", loc="left")
    ax.legend(ncol=len(MODELS), loc="upper left", bbox_to_anchor=(0, -0.16))
    save(fig, "thinking_length")


def task_overlap(results):
    tasks = sorted({t for _, t in next(iter(results.values()))}, key=int)
    solved = {m: {t for (_, t), v in rows.items() if v == "passed"} for m, rows in results.items()}
    counts = Counter(sum(t in s for s in solved.values()) for t in tasks)
    xs = list(range(len(MODELS) + 1))
    ys = [counts[x] for x in xs]
    fig, ax = plt.subplots(figsize=(6, 3.8))
    ax.bar(xs, ys, 0.6, color=SERIES[0], zorder=2)
    for x, y in zip(xs, ys):
        ax.text(x, y + 1.5, str(y), ha="center", fontsize=9, color=TEXT)
    ax.set_xticks(xs)
    ax.set_xlabel("Models that solve it with at least one prompt")
    ax.set_ylabel("Tasks")
    ax.yaxis.grid(True, color=GRID, zorder=0)
    ax.set_title("Tasks by number of models that solve them", loc="left")
    save(fig, "task_overlap")


def main():
    results = {model: load(model) for model in MODELS}
    pass_rates(results)
    outcomes(results)
    prompt_effect(results)
    thinking_length({model: load_rows(model) for model in MODELS})
    task_overlap(results)


if __name__ == "__main__":
    main()
