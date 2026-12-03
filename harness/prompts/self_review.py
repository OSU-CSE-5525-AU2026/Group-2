from .common import assistant, instruction, user

REVIEW = (
    "Check your C against the assembly instruction by instruction. Look for wrong control flow or loop "
    "bounds, wrong parameter, return or variable types (signedness, width, float versus double), missing "
    "or extra operations, wrong memory access sizes or offsets, wrong library calls, and a wrong return "
    "value on any path. Also make sure it compiles as standalone C with the #include lines it needs. "
    "Fix every mistake you find, then answer with the complete corrected function in a single ```c code "
    "block, even if nothing needed to change."
)


async def run(task, chat):
    messages = [instruction(task.asm, task.opt)]
    draft = await chat(messages)
    final = await chat([*messages, assistant(draft.text), user(REVIEW)])
    return [draft, final]
