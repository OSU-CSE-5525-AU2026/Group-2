import json
import re
import subprocess
import tempfile
from pathlib import Path

from .config import OPT_LEVELS
from .prompts.two_shot import EXAMPLES

SOURCES = EXAMPLES.parent


def disassemble(source: Path, opt: str) -> str:
    with tempfile.TemporaryDirectory() as tmp:
        main, exe = Path(tmp) / "main.c", Path(tmp) / "prog"
        main.write_text("int main(void) { return 0; }\n")
        subprocess.run(["gcc", f"-{opt}", "-fcf-protection", "-fPIE", "-pie", "-o", exe, source, main], check=True)
        dump = subprocess.run(["objdump", "-d", exe], check=True, capture_output=True, text=True).stdout
    body = dump.split("<func0>:\n", 1)[1].split("\n\n", 1)[0]
    lines = [line.split("\t")[-1].split("#")[0].strip() for line in body.split("\n")]
    lines = [re.sub(r"^retq$", "ret", re.sub(r"^(call|jmp)q ", r"\1  ", line)) for line in lines]
    return "<func0>:\n" + "\n".join(line for line in lines if line) + "\n"


def build() -> None:
    sources = sorted(SOURCES.glob("*.c"))
    examples = {
        opt: [{"name": s.stem, "c": s.read_text().strip(), "asm": disassemble(s, opt)} for s in sources]
        for opt in OPT_LEVELS
    }
    EXAMPLES.write_text(json.dumps(examples, indent=2) + "\n")
    print(f"wrote {len(sources)} examples x {len(OPT_LEVELS)} optimization levels to {EXAMPLES}")
