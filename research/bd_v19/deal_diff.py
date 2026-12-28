"""v18 vs v19 equivalence: deal-by-deal diff of two MT5 tester reports (Hebrew/any UI, deals table).
Usage: py -3.12 research/bd_v19/deal_diff.py A.htm B.htm"""
import html
import re
import sys
import pandas as pd


def deals(path):
    t = open(path, encoding="utf-16", errors="ignore").read()
    out = []
    for r in re.findall(r"<tr[^>]*>(.*?)</tr>", t, re.S):
        c = [html.unescape(re.sub("<[^>]+>", "", x)).strip() for x in re.findall(r"<td[^>]*>(.*?)</td>", r, re.S)]
        if len(c) >= 12 and re.match(r"\d{4}\.\d\d\.\d\d \d", c[0]) and c[11]:
            out.append(c[:13])
    D = pd.DataFrame(out).rename(columns={0: "time", 2: "symbol", 3: "type", 4: "dir", 5: "vol", 6: "price", 10: "profit", 11: "balance", 12: "comment"})
    for k in ("vol", "price", "profit", "balance"):
        D[k] = pd.to_numeric(D[k].str.replace(" ", "").str.replace(",", ""), errors="coerce")
    return D[D.balance.notna()].reset_index(drop=True)


a, b = deals(sys.argv[1]), deals(sys.argv[2])
key = ["time", "type", "dir", "vol", "price", "profit"]
print(f"A {len(a)} deals final {a.balance.iloc[-1]:,.2f} | B {len(b)} deals final {b.balance.iloc[-1]:,.2f}")
n = min(len(a), len(b))
same = (a.loc[:n - 1, key].astype(str).values == b.loc[:n - 1, key].astype(str).values).all(axis=1)   # str: NaN == NaN
first = None if same.all() else int((~same).argmax())
print(f"identical rows: {int(same.sum())}/{n}; lengths equal: {len(a) == len(b)}")
if first is not None:
    print("first difference at row", first)
    print(pd.concat([a.loc[max(0, first - 2):first + 3, key].add_prefix("A_"), b.loc[max(0, first - 2):first + 3, key].add_prefix("B_")], axis=1).to_string())
else:
    print("RESULT: deal-by-deal identical" if len(a) == len(b) else "RESULT: identical prefix, different length")
