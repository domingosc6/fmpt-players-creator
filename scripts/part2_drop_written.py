"""Take out of a country's Part 2 plan every player another written plan already
handled (the parked run above all: Karavaev, Frimpong, Manor Solomon), so neither
the XML nor the squad sheets get him twice. Done by hand for England and Italy
before this script (2026-12-12/14).

usage: py -X utf8 scripts/part2_drop_written.py <Country> [<Country> ...]
       rewrites work/part2/<Country>/plan.json (the old one kept as plan_full.json)
"""
import json
import os
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fm27_part2 as P  # noqa: E402


def handled(path):
    p = P.load_json(path)
    out = set()
    for rows in p.get("cj", {}).values():
        for r in rows:
            if isinstance(r, dict) and r.get("dbid"):
                out.add(int(r["dbid"]))
    for rows in p.get("pfs", {}).values():
        for r in rows:
            if str(r[6]).isdigit():
                out.add(int(r[6]))
    for e in p.get("xml", []):
        if isinstance(e, list) and len(e) > 2 and isinstance(e[2], int):
            out.add(e[2])
    return out


def main(countries):
    for c in countries:
        od = P.out_dir(c)
        done = set()
        for w in P.written_plans():
            if os.path.dirname(os.path.abspath(w)) != os.path.abspath(od):
                done |= handled(w)
        path = os.path.join(od, "plan.json")
        p = P.load_json(path)
        mine = handled(path)
        drop = mine & done
        if not drop:
            print("%s: nothing already written" % c)
            continue
        shutil.copy2(path, os.path.join(od, "plan_full.json"))
        names = sorted({e[1] for e in p["xml"] if e[2] in drop}
                       | {r["row"][0] for rows in p["cj"].values() for r in rows if r.get("dbid") in drop}
                       | {r[1] for rows in p["pfs"].values() for r in rows if str(r[6]).isdigit() and int(r[6]) in drop})
        p["cj"] = {k: [r for r in v if r.get("dbid") not in drop] for k, v in p["cj"].items()}
        p["cj"] = {k: v for k, v in p["cj"].items() if v}
        p["pfs"] = {k: [r for r in v if not (str(r[6]).isdigit() and int(r[6]) in drop)] for k, v in p["pfs"].items()}
        p["pfs"] = {k: v for k, v in p["pfs"].items() if v}
        p["xml"] = [e for e in p["xml"] if e[2] not in drop]
        p["later"] = [e for e in p["later"] if e[2] not in drop]
        P.save_json(p, path)
        print("%s: %d already written, taken out: %s" % (c, len(drop), ", ".join(names)))


if __name__ == "__main__":
    main(sys.argv[1:])
