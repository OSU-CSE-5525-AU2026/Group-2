from .common import INTRO, REQUIREMENTS, user

STEPS = """Before writing any code, work through the assembly in this order:
1. Signature: integer and pointer arguments arrive in %rdi, %rsi, %rdx, %rcx, %r8 and %r9, and floating-point arguments in %xmm0 to %xmm7. The result is returned in %eax/%rax or %xmm0. Use register widths (%edi versus %rdi), extensions (movsbl, movzbl, movslq) and scalar float instructions (ss versus sd) to pin down each type and its signedness.
2. Locals: which registers and stack slots hold local variables, and their types.
3. Control flow: map every jump target to the branches and loops it forms, with loop bounds and exit conditions. At higher optimization levels, loops may be rotated, unrolled or vectorized, and division by a constant may appear as a multiplication and shifts.
4. Memory: loads, stores, pointer arithmetic and array indexing, with element sizes.
5. Calls: which library functions are called, with which arguments, and how their results are used."""

PROMPT = "\n\n".join(
    [INTRO, STEPS, REQUIREMENTS, "Then answer with the complete function in a single ```c code block at the end.", "{asm}"]
)


async def run(task, chat):
    return [await chat([user(PROMPT.format(asm=task.asm, opt=task.opt))])]
