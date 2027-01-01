"""jd.py REFCLASS NEWCLASS [N]: first differences of javap -v without pool numbers."""
import difflib
import pathlib
import re
import subprocess
import sys

_HERE = str(pathlib.Path(__file__).resolve().parent)
if _HERE not in sys.path:
    sys.path.insert(0, _HERE)

from common import detect_java_home  # noqa: E402

JAVAP = str(detect_java_home() / "bin" / "javap")


def t(p):
    s = subprocess.run([JAVAP, "-v", "-p", p], capture_output=True, text=True).stdout.split("\n")
    return [
        re.sub(r"\s+", " ", re.sub(r"#\d+(, *\d+)?", "#", l))
        for l in s
        if not re.match(
            r"\s*#\d+ = |Classfile|\s*(Last modified|SHA-256|MD5)|\s*(constant pool|Constant pool)", l
        )
    ]


if __name__ == "__main__":
    a, b = t(sys.argv[1]), t(sys.argv[2])
    N = int(sys.argv[3]) if len(sys.argv) > 3 else 14
    d = [l for l in difflib.unified_diff(a, b, lineterm="", n=2) if l[:3] not in ("---", "+++")]
    print(len(d), "diff lines" if d else "only pool order/bytes")
    for l in d[:N]:
        print("  ", l[:150])
