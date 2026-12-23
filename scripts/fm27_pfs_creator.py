"""The Legends Creator on the players-for-script rows, merged into the FM27 country files.

The user's rules (2026-12-19): only the rows with a NEGATIVE PA (players going to a youth
team), all of them with today's creator; the Livorno and Salamanca tabs are left out. Each
player's changes go into the FM27 file whose Part 2 put him on the sheet, so a country stays
one file.

Which file: the Part 2 plans (`work/part2/<Country>/plan.json`, `parked_plan.json` and
`missed_plan.json`, and
Portugal's own `work/part2_pfs_by_tab.json` + `work/part2_plan.json`) list the sheet rows
each country wrote, by FM id (the Exists column). A row two countries wrote is settled in
`work/pfs_run/owners.json` ({"<dbid>": "<Country>"}, the user's answer); until then it is
left out and listed.

Merging, as fm27_purple does: on a player the file already touches (Portugal's parked
players, cleared in FM26), the file's own changes to the properties the creator owns
(career, spells, club, contract, retirement, type, honours, home-grown, loans) are removed;
the creator's type change and retirement clears go first in the file, the rest of its
changes last. Everything else the file has on him stays. A player FM27 has out on loan gets
the loan cleared before his new club (2026-12-22: the missed players were mostly out on loan,
and the creator writes no loan change). The file is copied to backup/
first ("before pfs creator <date>"), and a stamp in work/pfs_run/ refuses a second merge
of the same creator output.

Already created (user, 2026-12-21): a player whose record already has a playing history in
an FM27 file is created, and is never built or merged again. The sheet says so in a
"Created" column on every nation tab ("Yes (Spain)" / "No"), which `created` computes from
the files; `csv` skips a row marked Yes, and `merge` never replaces a career the file
already has (Diego Llorente, Mariano, Jese in Spain's file), whatever the sheet says.

Usage:
    py -X utf8 scripts/fm27_pfs_creator.py created [<pfs dir>]   (the Created column, per tab)
    py -X utf8 scripts/fm27_pfs_creator.py csv [<pfs dir>]   (default work/pfs2)
    py -X utf8 scripts/fm27_pfs_creator.py run [<Country> ...]
    py -X utf8 scripts/fm27_pfs_creator.py merge <Country>|--all [--dry-run]
"""
import collections
import csv
import datetime
import glob
import json
import os
import shutil
import subprocess
import sys
import re
import xml.etree.ElementTree as ET

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import paths  # noqa: E402

WD = os.path.join(ROOT, "work", "pfs_run")
OUT = os.path.join(ROOT, "creator", "out", "fm27_pfs")
LEFT_OUT_TABS = {"Livorno", "Salamanca"}
MERGED = {"Last 19", "Parked", "Missed"}          # merged plans: the per-country ones say the same, by file
UNIQ = 4294967297
CREATOR_OWNS = {"Plhs", "Pnph", "Pdob", "Pcti", "Pcjd", "PCNj", "Pcsd", "Pcex", "Ptyp", "PErt",
                "Pacl", "PPsT", "Pdcn", "Pird", "Pirc", "Pidd", "Pigd", "Phgc", "Phgn", "PLcl", "PLsd", "PLed"}
FIRST = {"Ptyp", "PErt"}


# ---- which rows, and which file -------------------------------------------------------

def negative_pa(row):
    try:
        return int(str(row.get("PA", "")).strip()) < 0
    except ValueError:
        return False


def already_created(row):
    """The sheet's Created column says Yes."""
    return str(row.get("Created", "")).strip().lower().startswith("yes")


def created_value(files):
    """The Created cell for a player whose playing history is in these FM27 files."""
    return "Yes (%s)" % ", ".join(sorted(files)) if files else "No"


RX = re.compile(rb'<large id="db_unique_id" value="(\d+)" />\s*<unsigned id="property" value="(\d+)" />')
PLHS = int.from_bytes(b"Plhs", "big")


def careers_in_files(fm27_dir):
    """uid -> the FM27 files whose changes write him a playing history."""
    out = collections.defaultdict(set)
    for f in sorted(glob.glob(os.path.join(fm27_dir, "FMPT Legends - * - target2026.xml"))):
        c = os.path.basename(f).split(" - ")[1]
        for u, p in RX.findall(open(f, "rb").read()):
            if int(p) == PLHS:
                out[int(u)].add(c)
    return out


def row_uids(row, by_key):
    """His FM id's record, and the record the creator made for him (a row whose id FM27
    lost is recreated under a new id: Vincent Manuba)."""
    out = []
    k = str(row.get("Exists", "")).strip()
    if k.isdigit():
        out.append(int(k) * UNIQ)
    made = by_key.get("%s|%s" % (row.get("Name", "").strip(), row.get("Season", "").strip()))
    if made:
        out.append(int(made))
    return out


def cmd_created(pfs_dir):
    """work/pfs_run/created.json: {tab: [Created value per row, in sheet order]}."""
    careers = careers_in_files(paths.fm27_dir())
    by_key = json.load(open(os.path.join(ROOT, "creator", "ids.json"), encoding="utf-8"))["by_key"]
    out, yes = {}, 0
    for f in sorted(glob.glob(os.path.join(pfs_dir, "*.csv"))):
        vals = []
        for r in csv.DictReader(open(f, encoding="utf-8")):
            vals.append(created_value(set().union(*[careers.get(u, set()) for u in row_uids(r, by_key)])))
        out[os.path.basename(f)[:-4]] = vals
        yes += sum(v != "No" for v in vals)
    os.makedirs(WD, exist_ok=True)
    json.dump(out, open(os.path.join(WD, "created.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d rows on %d tabs, %d already created -> %s" % (sum(map(len, out.values())), len(out), yes,
                                                           os.path.join(WD, "created.json")))


def plan_owners(part2_dir, portugal_tabs=None):
    """FM id -> set of countries whose Part 2 wrote his players-for-script row."""
    own = collections.defaultdict(set)

    def add(country, pfs):
        for rows in (pfs or {}).values():
            for r in rows:
                k = str(r[6]).strip()
                if k and k != "N":
                    own[k].add(country)

    for f in sorted(glob.glob(os.path.join(part2_dir, "*", "plan.json")) +
                    glob.glob(os.path.join(part2_dir, "*", "parked_plan.json")) +
                    glob.glob(os.path.join(part2_dir, "*", "missed_plan.json"))):
        c = os.path.basename(os.path.dirname(f))
        if c in MERGED:
            continue
        add(c, json.load(open(f, encoding="utf-8")).get("pfs"))
    if portugal_tabs:
        add("Portugal", portugal_tabs)
    return own


def assign(rows, owners, settled):
    """rows: (tab, row) with a negative PA. Returns ({country: [(tab, row)]}, unsettled, unmapped).
    One row per FM id (Fullkrug is on the sheet twice)."""
    out, unsettled, unmapped, seen = collections.defaultdict(list), [], [], set()
    for tab, r in rows:
        k = str(r.get("Exists", "")).strip()
        if k in seen:
            continue
        seen.add(k)
        cs = owners.get(k, set())
        if k in settled:
            out[settled[k]].append((tab, r))
        elif len(cs) == 1:
            out[next(iter(cs))].append((tab, r))
        elif cs:
            unsettled.append((tab, r, sorted(cs)))
        else:
            unmapped.append((tab, r))
    return out, unsettled, unmapped


def read_tabs(pfs_dir):
    rows, header = [], None
    for f in sorted(glob.glob(os.path.join(pfs_dir, "*.csv"))):
        tab = os.path.basename(f)[:-4]
        if tab in LEFT_OUT_TABS:
            continue
        rd = csv.DictReader(open(f, encoding="utf-8"))
        header = header or rd.fieldnames
        rows += [(tab, r) for r in rd if negative_pa(r) and not already_created(r)]
    return header, rows


def cmd_csv(pfs_dir):
    os.makedirs(WD, exist_ok=True)
    header, rows = read_tabs(pfs_dir)
    pt = collections.defaultdict(list)          # Portugal's Part 2 kept its own files (November)
    for f in ("part2_pfs_by_tab.json", "part2_plan.json"):
        p = os.path.join(ROOT, "work", f)
        if os.path.exists(p):
            d = json.load(open(p, encoding="utf-8"))
            for tab, rs in (d.get("pfs", {}) if "pfs" in d else d).items():
                pt[tab] += rs
    owners = plan_owners(os.path.join(ROOT, "work", "part2"), pt)
    so = os.path.join(WD, "owners.json")
    settled = json.load(open(so, encoding="utf-8")) if os.path.exists(so) else {}
    by, unsettled, unmapped = assign(rows, owners, settled)
    for old in glob.glob(os.path.join(WD, "*.csv")):
        os.remove(old)
    for country, rs in sorted(by.items()):
        with open(os.path.join(WD, "%s.csv" % country), "w", encoding="utf-8", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=header)
            w.writeheader()
            w.writerows(r for _, r in rs)
    json.dump({"rows": len(rows), "countries": {c: len(v) for c, v in sorted(by.items())},
               "unsettled": [[t, r["Name"], r["Exists"], cs] for t, r, cs in unsettled],
               "unmapped": [[t, r["Name"], r["Exists"]] for t, r in unmapped]},
              open(os.path.join(WD, "assign.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    print("%d negative-PA rows: %d in %d country CSVs, %d claimed by two countries, %d by none -> %s"
          % (len(rows), sum(map(len, by.values())), len(by), len(unsettled), len(unmapped), WD))
    for t, r, cs in unsettled:
        print("  two countries: %s / %s (%s): %s" % (t, r["Name"], r["Exists"], ", ".join(cs)))
    for t, r in unmapped:
        print("  no country: %s / %s (%s)" % (t, r["Name"], r["Exists"]))


# ---- the creator ------------------------------------------------------------------------

def all_xml(country):
    return os.path.join(OUT, country, "FMPT Legends - %s - all.xml" % country)


def cmd_run(countries):
    import writer_lock
    writer_lock.hold("fm27_pfs_creator run")
    todo = countries or sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(WD, "*.csv")))
    for c in todo:
        print("creator: %s" % c, flush=True)
        rc = subprocess.call([sys.executable, "-X", "utf8", os.path.join(ROOT, "creator", "create_legends.py"),
                              os.path.join(WD, "%s.csv" % c), "--target-season", "2026",
                              "--out-dir", os.path.join(OUT, c)])
        print("creator: %s done (exit %d)" % (c, rc), flush=True)


# ---- the merge ----------------------------------------------------------------------------

def prop(r):
    p = r.find('unsigned[@id="property"]')
    return int(p.get("value")).to_bytes(4, "big").decode("latin1") if p is not None else None


def uid(r):
    u = r.find('large[@id="db_unique_id"]')
    return u.get("value") if u is not None else None


def people_table(r):
    t = r.find('integer[@id="database_table_type"]')
    return t is not None and t.get("value") == "1"


def database_ids(records):
    """The FM ids of the database players these changes are on (uid = DBID x 4294967297)."""
    return {int(uid(r)) // UNIQ for r in records if uid(r) and people_table(r) and int(uid(r)) % UNIQ == 0}


def on_loan(dbids):
    """The FM ids FM27 has out on loan: the name index's club is not the contract club nor
    a side of it - the test fm27_part2's retirements use."""
    import fm27_fix as F
    import fm_names
    import name_rebuilt_records as nrr
    fm27, namer, docs = F.Edition(27), fm_names.Names(), nrr.people(sorted(dbids))
    out = set()
    for d in dbids:
        team = int(((docs.get(d) or {}).get("team") or {}).get("fm_id") or 0)
        own = fm27.contract_club(d) or 0
        if own > 0 and team and team != own and not F.club_family(team, own, namer):
            out.add(d)
    return out


def loan_clears(uids):
    import random
    from fm27_part2 import loan_clear
    return [loan_clear(u, random.Random(u)) for u in sorted(uids)]


def merge(file_records, creator_records, loaned=()):
    """The file's records with the creator's merged in: returns (records, removed, skipped).
    A player whose playing history the file already writes is created: his creator changes
    are left out (skipped = those uids). loaned: the uids whose loan is cleared, first."""
    has_career = {uid(r) for r in file_records if people_table(r) and prop(r) == "Plhs"}
    skipped = {uid(r) for r in creator_records if uid(r) in has_career}
    creator_records = [r for r in creator_records if uid(r) not in skipped]
    done = {uid(r) for r in creator_records if uid(r)}
    wrote = {(uid(r), prop(r)) for r in creator_records}
    keep = [r for r in file_records
            if not (uid(r) in done and people_table(r) and prop(r) in CREATOR_OWNS
                    # a date of birth the creator could not read stays as the file has it
                    and not (prop(r) == "Pdob" and (uid(r), "Pdob") not in wrote))]
    first = [r for r in creator_records if prop(r) in FIRST]
    rest = [r for r in creator_records if prop(r) not in FIRST]
    clears = loan_clears({int(u) for u in done if u and int(u) in loaned})
    return clears + first + keep + rest, len(file_records) - len(keep), skipped


def stamp_of(p):
    s = os.stat(p)
    return "%d %d" % (s.st_size, int(s.st_mtime))


def cmd_merge(countries, dry):
    import writer_lock
    if not dry:
        writer_lock.hold("fm27_pfs_creator merge")
    today = datetime.date.today().isoformat()
    for c in countries:
        cx, fx = all_xml(c), paths.fm27_file(c)
        paths.refuse_old(fx)
        if not os.path.exists(cx):
            print("%s: no creator output (%s)" % (c, cx))
            continue
        st = os.path.join(WD, "%s.merged" % c)
        if os.path.exists(st) and open(st).read() == stamp_of(cx):
            print("%s: this creator output is already merged, skipped" % c)
            continue
        cre = list(ET.parse(cx).getroot().find('list[@id="db_changes"]'))
        tree = ET.parse(fx)
        lst = tree.getroot().find('list[@id="db_changes"]')
        old = list(lst)
        loaned = {d * UNIQ for d in on_loan(database_ids(cre))}
        new, removed, skipped = merge(old, cre, loaned)
        cre = [r for r in cre if uid(r) not in skipped]
        players = len({uid(r) for r in cre if uid(r)})
        print("%s: %d players, %d creator changes in, %d of the file's changes replaced, %d loans cleared (%d -> %d)%s"
              % (c, players, len(cre), removed, len(loaned - {int(u) for u in skipped}), len(old), len(new),
                 ", %d already created and skipped" % len(skipped) if skipped else ""))
        if dry:
            continue
        backup = os.path.join(paths.fm27_dir(), "backup",
                              "FMPT Legends - %s - target2026 - before pfs creator %s.xml" % (c, today))
        os.makedirs(os.path.dirname(backup), exist_ok=True)
        if os.path.exists(backup):              # a second merge the same day keeps its own copy
            backup = backup[:-4] + datetime.datetime.now().strftime(" %H%M.xml")
        shutil.copy2(fx, backup)
        for r in old:
            lst.remove(r)
        lst.extend(new)
        tree.write(fx, encoding="utf-8", xml_declaration=False)
        open(st, "w").write(stamp_of(cx))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a or a[0] not in ("created", "csv", "run", "merge"):
        sys.exit(__doc__)
    if a[0] == "created":
        cmd_created(a[1] if len(a) > 1 else os.path.join(ROOT, "work", "pfs2"))
    elif a[0] == "csv":
        cmd_csv(a[1] if len(a) > 1 else os.path.join(ROOT, "work", "pfs2"))
    elif a[0] == "run":
        cmd_run(a[1:])
    else:
        rest = [x for x in a[1:] if x != "--dry-run"]
        cs = sorted(os.path.basename(f)[:-4] for f in glob.glob(os.path.join(WD, "*.csv"))) \
            if rest == ["--all"] else rest
        cmd_merge(cs, "--dry-run" in a)
