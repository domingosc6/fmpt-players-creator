"""Merge several countries' Part 2 plans into one, so the squad sheets are exported,
written and read back once for all of them instead of once per country.

Youth rows and players-for-script rows are concatenated per sheet/tab, a player
(DBID) only once. The XML and delete-later lists stay per country (`xml <Country>`
reads each country's own plan); only `youth` and `pfs` run on the merged plan.

usage: py -X utf8 scripts/part2_merge_plans.py <Name> <Country> [<Country> ...]
       -> work/part2/<Name>/plan.json
then:  fm27_part2.py youth <Name> / pfs <Name>   (and `written <Country>` for each)
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main(name, countries):
    cj, pfs, seen_cj, seen_pfs = defaultdict(list), defaultdict(list), set(), set()
    for c in countries:
        with open(os.path.join(ROOT, "work", "part2", c, "plan.json"), encoding="utf-8") as fh:
            p = json.load(fh)
        for key, rows in p["cj"].items():
            for r in rows:
                k = r.get("dbid") if isinstance(r, dict) else tuple(r)
                if k in seen_cj:
                    print("youth row twice, kept once:", c, r)
                    continue
                seen_cj.add(k)
                cj[key].append(r)
        for tab, rows in p["pfs"].items():
            for r in rows:
                if r[6] in seen_pfs:
                    print("players-for-script row twice, kept once:", c, r[1])
                    continue
                seen_pfs.add(r[6])
                pfs[tab].append(r)
    od = os.path.join(ROOT, "work", "part2", name)
    os.makedirs(od, exist_ok=True)
    with open(os.path.join(od, "plan.json"), "w", encoding="utf-8") as fh:
        json.dump({"country": name, "countries": countries, "cj": cj, "pfs": pfs, "xml": [], "later": []},
                  fh, ensure_ascii=False, indent=1)
    print("%s: %d youth rows in %d tabs, %d players-for-script rows in %d tabs"
          % (name, sum(map(len, cj.values())), len(cj), sum(map(len, pfs.values())), len(pfs)))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2:])
