#!/usr/bin/env bash
# dfcmp.sh [EXE]: compare redeye output on Dialogflow v2 proto against cached ref17 jar.
set -euo pipefail
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
# shellcheck source=_env.sh
source "$HERE/_env.sh"
SP="$(gcj_work_dir)"
G="$(gcj_root_dir)"
J="$(gcj_detect_java_home)"
export JAVA_HOME="$J"
EXE="${1:-$SP/incwork/redeye-9}"
N="java-dialogflow__proto-google-cloud-dialogflow-v2"
O="$G/prof/dfver"
CP_ARG="$G/prof/df.cp.arg"

mkdir -p "$G/prof"
rm -rf "$O"
gcj_write_cp_argfile "$CP_ARG" "$G/prof/df.cp"

if [ -e "$EXE" ]; then
    EXE="$(python3 -I -c 'import os,sys; print(os.path.abspath(sys.argv[1]))' "$EXE")"
fi

cd "$G"
REDEYE_TRACE=1 "$EXE" --verbose -nowarn -proc:none --release 17 "@$CP_ARG" -d "$O" "@$G/ref17/$N.files" 2>&1 \
    | grep -E 'tier=[A-Z][a-z]*$|Normal|native=' | head -5 || true
python3 -I - "$O" "$G/ref17/$N.jar" <<'PY'
import os
import sys
import zipfile

o, j = sys.argv[1:3]
with zipfile.ZipFile(j) as z:
    a = {n: z.read(n) for n in z.namelist() if n.endswith(".class")}
b = {
    os.path.relpath(os.path.join(d, f), o): open(os.path.join(d, f), "rb").read()
    for d, _, fs in os.walk(o)
    for f in fs
    if f.endswith(".class")
}
print(
    "javac",
    len(a),
    "redeye",
    len(b),
    "identical",
    sum(a[k] == b.get(k) for k in a),
    "differ",
    [k for k in a if a[k] != b.get(k)][:5],
    "extra",
    [k for k in b if k not in a][:3],
)
PY
