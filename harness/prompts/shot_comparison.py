from .common import assistant, instruction
from .few_shot import examples


class Shots:
    def __init__(self, count: int):
        self.count = count

    async def run(self, task, chat):
        messages = []
        for ex in examples()[task.opt][: self.count]:
            messages += [instruction(ex["asm"], task.opt), assistant(f"```c\n{ex['c']}\n```")]
        return [await chat([*messages, instruction(task.asm, task.opt)])]


class NoPrompt:
    async def run(self, task, chat):
        return [await chat([{"role": "user", "content": task.asm}])]


one_shot = Shots(1)
two_shot = Shots(2)
no_prompt = NoPrompt()
