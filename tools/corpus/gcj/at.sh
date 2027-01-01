#!/usr/bin/env bash
# at.sh FILE OFFSET [BEFORE AFTER]
set -euo pipefail
python3 -I - "$@" <<'PY'
import sys
b = open(sys.argv[1], "rb").read()
o = int(sys.argv[2])
x = int(sys.argv[3]) if len(sys.argv) > 3 else 300
y = int(sys.argv[4]) if len(sys.argv) > 4 else 200
print("line", b[:o].count(b"\n") + 1)
print(b[max(0, o - x) : o].decode("utf8", "replace") + "<<>>" + b[o : o + y].decode("utf8", "replace"))
PY
