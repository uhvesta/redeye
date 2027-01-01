"""tab.py OUT.jsonl: tabular summary of per-module javac vs redeye timings and byte diffs."""
import json
import sys

print(f"{'module':52}{'files':>6}{'MB':>6} | rel  javac s/cpu/rss | redeye s/cpu/rss tier differ")
for l in open(sys.argv[1], encoding="utf-8"):
    d = json.loads(l)
    for k, v in d.get("runs", {}).items():
        j = v["javac"]
        r = v.get("rd")
        tail = (
            f"{r['s']:7.2f} {r['cpu'] or 0:7.2f} {r['rss']:4}M {r['tier']} differ={v['differ']}/{v['classes']}"
            if r
            else "JAVAC FAILS"
            if v["rc"]
            else "-"
        )
        print(
            f"{d['m'][-52:]:52}{d['files']:6}{d.get('bytes', 0) / 1e6:6.1f} | "
            f"{k:>2} {j['s']:7.2f} {j['cpu'] or 0:7.2f} {j['rss']:4}M | {tail}"
        )
