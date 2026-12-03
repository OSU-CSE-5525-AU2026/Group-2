import hashlib
import inspect

from . import common, few_shot, self_review, shot_comparison, structured, zero_shot

STRATEGIES = {
    "zero_shot": zero_shot,
    "structured": structured,
    "self_review": self_review,
    "few_shot": few_shot,
    "one_shot": shot_comparison.one_shot,
    "two_shot": shot_comparison.two_shot,
    "no_prompt": shot_comparison.no_prompt,
}


def version(name: str) -> str:
    module = inspect.getmodule(STRATEGIES[name].run)
    source = inspect.getsource(common) + inspect.getsource(module)
    if module is shot_comparison:
        source += inspect.getsource(few_shot)
    if module in (few_shot, shot_comparison) and few_shot.EXAMPLES.exists():
        source += few_shot.EXAMPLES.read_text()
    return hashlib.sha256(source.encode()).hexdigest()[:12]
