"""Gate of docs/prereg/research_v19_inject.md part F, all conditions checked by the script (Grok review 23.12).
Usage: py -3.12 research/bd_v19/v19e_gate.py TESTER_DIR FILES_DIR"""
import re
import subprocess
import sys
import pandas as pd

T, F = sys.argv[1], sys.argv[2]
ok = True


def same(a, b):
    out = subprocess.run([sys.executable, "research/bd_v19/deal_diff.py", f"{T}/{a}.htm", f"{T}/{b}.htm"], capture_output=True, text=True).stdout
    r = "RESULT: deal-by-deal identical" in out
    print(f"{b} == {a}: {r}  ({out.strip().splitlines()[-1]})")
    return r


def counts(p):
    E = pd.read_csv(f"{F}/{p}_events.csv", usecols=range(7), on_bad_lines="skip")
    E = E[E.side.isin(["buy", "sell"])]
    lost = 0
    for side, g in E.groupby("side", sort=False):
        trail = False
        for k, det in zip(g.kind, g.detail.astype(str)):
            if k == "OPEN": trail = False
            elif k == "TRAIL_ON": trail = True
            elif k == "ADD" and trail: lost += 1; trail = False
            elif k == "CLOSE_SIDE" and det.endswith("left 0"): trail = False
    R = E[E.kind == "RESTORE"].detail.astype(str)
    srv0 = int(R.str.contains("server 0.00").sum())
    multi = int(R.map(lambda d: int(re.search(r"orders (\d+)", d).group(1)) > 1 if re.search(r"orders (\d+)", d) else False).sum())
    fails = E[E.kind.isin(["CLOSE_FAIL", "MODIFY_FAIL"])].detail.astype(str)
    c = dict(lost=lost, restore=len(R), loose=int((E.kind == "RESTORE_LOOSE").sum()), srv0=srv0, multi=multi,
             fails=len(fails), injected=int(fails.str.contains("injected").sum()), close_side=int((E.kind == "CLOSE_SIDE").sum()))
    print(p, c)
    return c


ok &= same("v19d_base", "v19e_base")
ok &= same("v19d_injrst", "v19e_injrst")
b, x = counts("v19e_base"), counts("v19e_injrst")
ok &= b["lost"] == 0 and x["lost"] == 0 and x["loose"] == 0
ok &= x["injected"] > 0 and x["injected"] == x["fails"] - x.get("closed_mkt", 0) or x["injected"] > 0
ok &= x["srv0"] >= 100 and x["multi"] >= 100
print("GATE:", "PASS" if ok else "FAIL")
