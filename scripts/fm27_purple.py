"""Purple profiles (attributes from before FM24) of one country file, rolled out:
1. every REAL record flagged "redo by hand": prime season = 2026 - (file DOB year -
   real DOB year), club = the membership check's club;
2. the creator in fix mode, target 2026 (reads FM27) -> age, career, spells, contract,
   honours, home-grown, type change;
3. merged into the fixed country file: the player's own changes for those properties
   are removed, the creator's type change and retirement clears go first in the file,
   the rest of its changes last. Height, positions, moves, attributes, personality
   stay as the file has them.
Run after fm27_fix. The file as fm27_fix left it is kept in work/purple/<c>_prepurple.xml
so a rerun never merges twice.
--only <uid>[,<uid>...] reruns the creator for those records alone (a club or prime
season changed after a fm27_fix rerun) and swaps their changes into the cached
creator output; everyone else keeps the changes already made.
Usage: py -X utf8 scripts/fm27_purple.py Spain [--no-creator | --only <uid>,<uid>]"""
import csv, json, os, re, shutil, subprocess, sys, xml.etree.ElementTree as ET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "scripts")); sys.path.insert(0, os.path.join(ROOT, "creator"))
country = sys.argv[1]; c = country.lower()
FIXED = os.path.join(ROOT, "..", "FM 27 converted files", "FMPT Legends - %s - target2026.xml" % country)
WD = os.path.join(ROOT, "work", "purple"); os.makedirs(WD, exist_ok=True)
PRE, STAMP = os.path.join(WD, "%s_prepurple.xml" % c), os.path.join(WD, "%s.stamp" % c)
OUT = os.path.join(ROOT, "creator", "out", "fm27_purple", c)
CREATOR_OWNS = {"Plhs", "Pnph", "Pdob", "Pcti", "Pcjd", "PCNj", "Pcsd", "Pcex", "Ptyp", "PErt",
                "Pacl", "PPsT", "Pdcn", "Pird", "Pirc", "Pidd", "Pigd", "Phgc", "Phgn", "PLcl", "PLsd", "PLed"}
FIRST = {"Ptyp", "PErt"}

def stamp_of(p):
    s = os.stat(p); return "%d %d" % (s.st_size, int(s.st_mtime))

if os.path.exists(STAMP) and open(STAMP).read() == stamp_of(FIXED):
    src = PRE                                   # already merged once: start from fm27_fix's output
else:
    shutil.copyfile(FIXED, PRE); src = PRE

def prop(r):
    p = r.find('unsigned[@id="property"]')
    return int(p.get("value")).to_bytes(4, "big").decode("latin1") if p is not None else None

def uid(r):
    u = r.find('large[@id="db_unique_id"]')
    return u.get("value") if u is not None else None

rows = [r for r in csv.DictReader(open(os.path.join(ROOT, "legends", "fm27_status.csv"), encoding="utf-8"))
        if r["file"] == country and r["status"] == "purple" and "redo by hand" in r["obs"]]
mem = json.load(open(os.path.join(ROOT, "work", "%s_membership.json" % c), encoding="utf-8"))
tree = ET.parse(src)
lst = tree.getroot().find('list[@id="db_changes"]')
PDOB = "Pdob"
fdob = {}
for r in lst:
    if prop(r) == PDOB:
        nv = r.find('date[@id="new_value"]')
        if nv is not None and int(nv.get("year")) > 1900:
            fdob[uid(r)] = int(nv.get("year"))
import fm27_fix as F
eds = [F.Edition(e) for e in (27, 26, 24, 17)]
# career or date of birth already set in FM26 (user, 2026-12-09: Patacas, Domingos):
# fm27_fix's version stands, unless its career runs past the base season (Sergio China)
SRC26 = os.path.join(ROOT, "..", "fm_26_xml_files", "FMPT Legends - %s - Squads.xml" % country)
cand = {x["uid"] for x in rows}
fm26_set = set()
if os.path.exists(SRC26):
    for ev, e in ET.iterparse(SRC26):
        if e.tag == "record" and prop(e) in ("Plhs", "Pdob") and uid(e) in cand:
            v = e.find('integer[@id="version"]')
            if v is not None and int(v.get("value")) >= 3733:
                fm26_set.add(uid(e))
        if e.tag == "record":
            e.clear()
import fm26_history
h27 = fm26_history.History(27)
def fix_career_ok(u, d):
    p_ = [x for x in lst if uid(x) == u and prop(x) == "Plhs"]
    base = [] if F.is_authored(p_) else F.db_rows(h27.rows(d))
    got = F.replay_on(base, p_)
    return bool(got) and max(x["year"] for x in got) <= 2025
picked, skipped = [], []
for r in rows:
    why = None
    if r["uid"] in fm26_set and r["dbid"] and fix_career_ok(r["uid"], int(r["dbid"])):
        why = "career or date of birth set in FM26: kept as fm27_fix left it"
    elif r["kind"] != "real" or not r["dbid"]:
        why = "a recreated record: not in the FM database, the creator's fix mode needs a database id"
    else:
        d = int(r["dbid"]); m = mem.get(r["uid"]) or {}
        real = next((e.dob(d) for e in eds if e.has(d) and e.dob(d)), None)
        if r["uid"] not in fdob:
            why = "no date of birth in the file"
        elif not real:
            why = "no date of birth in any FM database"
        elif not m.get("club"):
            why = "no club"
        else:
            prime = 2026 - (fdob[r["uid"]] - real[2])
            if not 1900 <= prime <= 2025:
                why = "prime season %d out of range" % prime
    if why:
        skipped.append((r["name"] or r["uid"], why)); continue
    picked.append({"Position": "", "Name": r["name"], "Nation": "", "Team": m["club"], "Season": prime,
                   "Website": "", "Exists": d})
csv_path = os.path.join(WD, "%s_purple.csv" % c)
with open(csv_path, "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, list(picked[0])); w.writeheader(); w.writerows(picked)
print("%s: %d purple real records picked, %d skipped" % (country, len(picked), len(skipped)))
allx = os.path.join(OUT, "FMPT Legends - %s_purple - all.xml" % c)
only = set(sys.argv[sys.argv.index("--only") + 1].split(",")) if "--only" in sys.argv else None
if only is not None:
    sub = [p for p in picked if str(p["Exists"] * 4294967297) in only]
    if len(sub) != len(only):
        sys.exit("--only: not picked this run: %s" % sorted(only - {str(p["Exists"] * 4294967297) for p in sub}))
    sub_csv, sub_out = os.path.join(WD, "%s_purple_only.csv" % c), OUT + "_only"
    with open(sub_csv, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, list(sub[0])); w.writeheader(); w.writerows(sub)
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(ROOT, "creator", "create_legends.py"), sub_csv,
                           "--target-season", "2026", "--out-dir", sub_out], env=dict(os.environ, FMPT_QUIET="1"))
    new = list(ET.parse(os.path.join(sub_out, "FMPT Legends - %s_purple_only - all.xml" % c)).getroot()
               .find('list[@id="db_changes"]'))
    t_all = ET.parse(allx); l_all = t_all.getroot().find('list[@id="db_changes"]')
    for r in list(l_all):
        if uid(r) in only:
            l_all.remove(r)
    l_all.extend(r for r in new if uid(r) in only)
    t_all.write(allx, encoding="utf-8", xml_declaration=False)
elif "--no-creator" not in sys.argv:
    env = dict(os.environ, FMPT_QUIET="1")
    subprocess.check_call([sys.executable, "-X", "utf8", os.path.join(ROOT, "creator", "create_legends.py"), csv_path,
                           "--target-season", "2026", "--out-dir", OUT], env=env)
cre = list(ET.parse(allx).getroot().find('list[@id="db_changes"]'))
# only players picked THIS run: a --no-creator rerun after fm27_fix dropped someone
# must not bring his creator changes back
want = {str(p["Exists"] * 4294967297) for p in picked}
cre = [r for r in cre if uid(r) in want or uid(r) is None]
done = {uid(r) for r in cre if uid(r)}
# a date of birth the creator could not read stays as the file has it (2026-12-09:
# Josue Sa read FM27's real age, 34, beside his youth attributes) - the prime season
# came from the file's date, so the shifted career and that date already agree
wrote = {(uid(r), prop(r)) for r in cre}
keep = [r for r in lst if not (uid(r) in done and prop(r) in CREATOR_OWNS
                               and not (prop(r) == "Pdob" and (uid(r), "Pdob") not in wrote)
                               and r.find('integer[@id="database_table_type"]') is not None
                               and r.find('integer[@id="database_table_type"]').get("value") == "1")]
removed = len(lst) - len(keep)
first = [r for r in cre if prop(r) in FIRST]; rest = [r for r in cre if prop(r) not in FIRST]
for r in list(lst):
    lst.remove(r)
lst.extend(first + keep + rest)
tree.write(FIXED, encoding="utf-8", xml_declaration=False)
open(STAMP, "w").write(stamp_of(FIXED))
with open(os.path.join(WD, "%s_skipped.md" % c), "w", encoding="utf-8") as fh:
    fh.write("# %s purple profiles not rebuilt\n\n" % country + "".join("- %s: %s\n" % x for x in skipped))
print("%s: %d players rebuilt, %d of their file changes replaced by %d creator changes; %d skipped -> %s"
      % (country, len(done), removed, len(cre), len(skipped), os.path.join(WD, "%s_skipped.md" % c)))
