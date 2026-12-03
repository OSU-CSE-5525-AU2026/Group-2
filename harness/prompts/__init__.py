import hashlib
import inspect

from . import common, self_review, structured, two_shot, zero_shot

STRATEGIES = {
    "zero_shot": zero_shot,
    "two_shot": two_shot,
    "structured": structured,
    "self_review": self_review,
}


def version(name: str) -> str:
    module = STRATEGIES[name]
    source = inspect.getsource(common) + inspect.getsource(module)
    if module is two_shot and two_shot.EXAMPLES.exists():
        source += two_shot.EXAMPLES.read_text()
    return hashlib.sha256(source.encode()).hexdigest()[:12]
