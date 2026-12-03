INTRO = (
    "Decompile this x86-64 function to C. The assembly below is objdump output in AT&T syntax for a "
    "function named func0, compiled by gcc with -{opt}. Calls to C library functions show the "
    "function's name, such as <malloc@plt>."
)

REQUIREMENTS = (
    "Write C source for func0 that compiles and behaves exactly like the assembly for every input. "
    "Match its signature exactly: parameter and return types, including pointer levels, signedness, "
    "integer width, and float versus double. Include the #include lines it needs, and do not write "
    "main or any tests."
)

ANSWER = "Answer with the complete function in a single ```c code block."

INSTRUCTION = "\n\n".join([INTRO, REQUIREMENTS, ANSWER, "{asm}"])


def user(text: str) -> dict:
    return {"role": "user", "content": text}


def assistant(text: str) -> dict:
    return {"role": "assistant", "content": text}


def instruction(asm: str, opt: str) -> dict:
    return user(INSTRUCTION.format(asm=asm, opt=opt))
