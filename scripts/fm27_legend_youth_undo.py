"""Undo the youth rules on legends who are 21 or older, and Maldini's stray FM20 pass.

User, 2026-12-21. Two youth rules took every legend born in 2005 or later (and, in
`fm27_finish.py`, anyone listed in a youth tab), legends included: Pele and Ronaldo read
PA -10, George Best -95, Joel Obi -4.
- `fm27_fix.py` appended a PPAB with the negative code (odvl = the fixed PA), and
  `fm27_finish.py` step 4 did the same where fix had not.
- `fm27_finish.py` step 4 also set caps, goals, youth caps and youth goals to 0 and
  cleared the debut and first-goal dates: six changes in a row, Piap Pigl Puia Puig
  then Pidd Pigd.
Both scripts now take only players under 21 on 1 July 2026 (`fm27_fix.under_21`), and
finish never clears caps. This puts the files where the new rules would have left them:
- the negative-PA change is removed from every legend who is not under 21; where the PA
  he gets back is below his CA it is raised to CA, as fix does (user, 2026-11-14);
- the caps group is removed from every legend, whatever his age.
A change is ours only if it is the exact code `negative_pa(odvl)` with a positive odvl
and the FM26 source has no such change on that record (the user's own FM26 work stays).
The creator writes its PA with odvl 0, so its changes never match.

Maldini (Italy, record 45): an FM20 pass (build 2961) made on Rodney Strasser's record
(born 30/3/1990, TPS Turku) was linked onto his. Its changes go: PA -7, reputations, caps
0, cleared second nationality and shirt number.

Every file is copied to backup/ first ("before legend youth undo <date>").

Usage:
    py -X utf8 scripts/fm27_legend_youth_undo.py [<Country> ...] [--dry-run]
"""
import argparse
import csv
import datetime
import glob
import os
import random
import shutil
import sys
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path[:0] = [HERE, os.path.join(ROOT, "creator")]

import build             # noqa: E402
import paths             # noqa: E402
import progress          # noqa: E402

CAPS_GROUP = ("Piap", "Pigl", "Puia", "Puig", "Pidd", "Pigd")
MALDINI = ("Italy", "193273528365", "2961")     # (file, record, build of the stray pass)


def fourcc(v):
    return int(v).to_bytes(4, "big").decode("latin1")


def parts(rec):
    u = rec.find('large[@id="db_unique_id"]')
    p = rec.find('unsigned[@id="property"]')
    v = rec.find('integer[@id="version"]')
    return (u.get("value") if u is not None else None, fourcc(p.get("value")) if p is not None else None,
            v.get("value") if v is not None else None)


def int_of(el):
    if el is None or el.tag not in ("integer", "unsigned"):
        return None
    s = el.get("value") or ""
    return int(s) if s.lstrip("-").isdigit() else None


def legends(country):
    with open(os.path.join(ROOT, "legends", "players_index.csv"), encoding="utf-8") as fh:
        return {r["uid"] for r in csv.DictReader(fh) if r["file"] == country and r["legend"] == "yes"}


def fm26_pas(country, uids):
    """{uid: {PPAB / PPAR values}} the FM26 source writes: the user's own PA work."""
    src = os.path.join(paths.fm26_dir(), "FMPT Legends - %s - Squads.xml" % country)
    out = {}
    if not os.path.exists(src):
        progress.say("no FM26 source for %s", country)
        return out
    for rec in ET.parse(src).getroot().find('list[@id="db_changes"]'):
        u, p, _ = parts(rec)
        if u in uids and p in ("PPAB", "PPAR"):
            out.setdefault(u, set()).add(int_of(rec.find('*[@id="new_value"]')))
    return out


def run(country, dry, F):
    path = os.path.join(paths.fm27_dir(), "FMPT Legends - %s - target2026.xml" % country)
    tree = ET.parse(path)
    lst = tree.getroot().find('list[@id="db_changes"]')
    recs = list(lst)
    leg = legends(country)
    user_pa = fm26_pas(country, leg)
    born, ca = {}, {}
    for rec in recs:
        u, p, _ = parts(rec)
        if u in leg and p == "Pdob":
            nv = rec.find('*[@id="new_value"]')
            if nv is not None and nv.tag == "date" and int(nv.get("year")) > 1901:
                born[u] = (int(nv.get("day")), int(nv.get("month")), int(nv.get("year")))
        elif u in leg and p == "PCAB":
            v = int_of(rec.find('*[@id="new_value"]'))
            if v is not None:
                ca[u] = v
    U = 4294967297
    fm27 = F.Edition(27)
    drop, pa_back, caps_back, raise_ = set(), {}, set(), []
    for i, rec in enumerate(recs):
        u, p, b = parts(rec)
        if u is None:
            continue
        if country == MALDINI[0] and u == MALDINI[1] and b == MALDINI[2]:
            drop.add(i)
            continue
        if u not in leg:
            continue
        if p == "PPAB":
            nv, ov = int_of(rec.find('*[@id="new_value"]')), int_of(rec.find('*[@id="odvl"]'))
            if nv is None or ov is None or not (nv < 0 < ov) or F.negative_pa(ov) != nv:
                continue
            if nv in user_pa.get(u, ()):
                continue
            d = int(u) // U if int(u) % U == 0 else None
            bn = born.get(u) or (fm27.dob(d) if d and fm27.has(d) else None)
            if F.under_21(bn):
                continue
            drop.add(i)
            pa_back[u] = ov
        elif p == "Piap" and i + 5 < len(recs):
            grp = [parts(recs[i + k]) for k in range(6)]
            if [g[1] for g in grp] != list(CAPS_GROUP) or any(g[0] != u for g in grp):
                continue
            if any(int_of(recs[i + k].find('*[@id="new_value"]')) != 0 for k in range(4)):
                continue
            if any(recs[i + k].find('*[@id="new_value"]').tag != "null" for k in (4, 5)):
                continue
            drop.update(range(i, i + 6))
            caps_back.add(u)
    add = []
    for u, pa in pa_back.items():
        c = ca.get(u)
        if c is None:
            d = int(u) // U if int(u) % U == 0 else None
            if d and fm27.has(d):
                c = fm27.ca_pa(d)[0]
        if c and 0 < pa < c:
            add.append(build.int_op(int(u), "PPAB", c, random.Random(int(u)), odvl=pa))
            raise_.append(u)
    progress.say("%s: PA back on %d legends (%d raised to CA), caps back on %d, %d changes removed",
                 country, len(pa_back), len(raise_), len(caps_back), len(drop))
    if not dry and (drop or add):
        stamp = datetime.date.today().isoformat()
        bak = os.path.join(paths.fm27_dir(), "backup",
                           "FMPT Legends - %s - target2026 - before legend youth undo %s.xml" % (country, stamp))
        if os.path.exists(bak):
            bak = bak[:-4] + datetime.datetime.now().strftime(" %H%M") + ".xml"
        shutil.copy2(path, bak)
        for i in sorted(drop, reverse=True):
            lst.remove(recs[i])
        for op in add:
            lst.append(op)
        tree.write(path, encoding="unicode", xml_declaration=False)
    return dict(country=country, pa=len(pa_back), raised=len(raise_), caps=len(caps_back),
                removed=len(drop), added=len(add))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("countries", nargs="*")
    ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    import fm27_fix as F
    import writer_lock
    countries = a.countries or sorted(os.path.basename(f).split(" - ")[1] for f in glob.glob(
        os.path.join(paths.fm27_dir(), "FMPT Legends - * - target2026.xml")))
    writer_lock.hold("fm27_legend_youth_undo")
    if True:
        tot = {}
        for c in countries:
            r = run(c, a.dry_run, F)
            print("%-14s PA back %4d (raised %3d)  caps back %4d  removed %5d  added %3d" % (
                c, r["pa"], r["raised"], r["caps"], r["removed"], r["added"]))
            for k, v in r.items():
                if k != "country":
                    tot[k] = tot.get(k, 0) + v
        print("total", tot)


if __name__ == "__main__":
    main()
