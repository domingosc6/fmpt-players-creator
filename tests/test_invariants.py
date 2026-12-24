"""Things that must hold across every file, every time: run after a country run
(py -X utf8 -m pytest -m slow) and before committing state."""
import csv, glob, json, os, subprocess
import xml.etree.ElementTree as ET
import pytest
import clean_import as ci
import convert_edition as CE
import xmlkit as X
from conftest import ROOT, STATUS, FM26_DIR, FM27_DIR, need

FILES = sorted(glob.glob(os.path.join(FM27_DIR, "FMPT Legends - * - target2026.xml")))
EDITOR_NO_RANDOM = {"Ptaj", "PLcl", "Pnaj"}       # FM26's own files write these without a db_random_id
COLOURS = {"green", "orange", "yellow", "red", "blue", "purple", "pink", "dropped"}


def country(path):
    return os.path.basename(path)[len("FMPT Legends - "):-len(" - target2026.xml")]


# ---------------------------------------------------------------- the FM27 files

@pytest.mark.data
@pytest.mark.slow
@pytest.mark.parametrize("path", FILES, ids=[country(f) for f in FILES])
def test_fm27_file(path):
    """Every change carries a db_random_id (one written without it does not take);
    no FM24 weight (FM27 shows it as a failed row); no season past 2026; every
    record the file creates has its ADDR before its first change."""
    root = ET.parse(path).getroot()
    created, seen, bad, plhs = set(), set(), [], {}
    players, names, clubs, spells = set(), {}, set(), {}
    for r in root.find('.//list[@id="db_changes"]'):
        p = r.find('unsigned[@id="property"]')
        prop = X.unfourcc(p.get("value")) if p is not None else None
        u = r.find('large[@id="db_unique_id"]')
        uid = u.get("value") if u is not None else None
        # the editor itself writes Ptaj, Pnaj (jobs) and PLcl (loan club) without one
        if r.find('integer[@id="db_random_id"]') is None and prop not in EDITOR_NO_RANDOM:
            bad.append("no db_random_id: %s on %s" % (prop, uid))
        if prop == "ADDR":
            made = r.find('record[@id="new_value"]/large[@id="db_unique_id"]').get("value")
            created.add(made)
            kind = r.find('record[@id="new_value"]/unsigned[@id="dcty"]')
            if kind is not None and kind.get("value") == "2":
                players.add(made)
            continue
        seen.add(uid)
        if prop == "Pwes":
            bad.append("FM24 weight on %s" % uid)
        if prop == "Plhs":
            plhs.setdefault(uid, []).append(r)
        if prop in ("Pfna", "Psna", "Pcna"):
            names.setdefault(uid, {})[prop] = (r.find('*[@id="new_value"]').get("value") or "").strip()
        if prop == "Pcti":
            clubs.add(uid)
        if prop == "Pnph":
            spells.setdefault(uid, []).append(r)
    # a career's FINAL state, replayed as the editor does: a row may pass through a
    # later season on its way to an earlier one (Ingesson's FM17 relabels, +10)
    for uid, ops in plhs.items():
        years = [row["year"] for row in ci.replay(ops) if row["year"] not in CE.SENTINELS]
        if years and max(years) > 2026:
            bad.append("career ends %d on %s" % (max(years), uid))
    # a player the file creates has no FM record to lend him a name or a club (user,
    # 2026-12-24: seven nameless legends in England, Bobby Charlton with no club)
    for uid in players & set(plhs):
        if not any(names.get(uid, {}).values()):
            bad.append("no name on %s" % uid)
        if uid not in clubs and any(s["left"] is None for s in CE.replay_spells(spells.get(uid, []))):
            bad.append("his spell is open but no club is set on %s" % uid)
    assert not bad, bad[:10]


@pytest.mark.data
@pytest.mark.slow
def test_old_copies_untouched():
    """FM 27 converted files/old holds the unfixed copies - nothing ever writes there."""
    old = glob.glob(os.path.join(FM27_DIR, "old", "*.xml"))
    if not old:
        pytest.skip("no old/ copies here")
    newest_fix = max(os.path.getmtime(f) for f in FILES)
    assert all(os.path.getmtime(f) < newest_fix for f in old)


# ---------------------------------------------------------------- the converter, on a real file

@pytest.mark.data
@pytest.mark.slow
def test_portugal_converts_plus_one(tmp_path):
    """The validation of 2026-11-10, made repeatable: every change in, every change
    out; every player date one year on; no old value moved."""
    src = need(os.path.join(FM26_DIR, "FMPT Legends - Portugal - Squads.xml"))
    out = tmp_path / "pt.xml"
    CE.convert(src, str(out), 1, False, False, None, "all", False, False, False, None, 2025, True)
    a = ET.parse(src).getroot().find('.//list[@id="db_changes"]')
    b = ET.parse(str(out)).getroot().find('.//list[@id="db_changes"]')
    assert len(a) == len(b)
    staff = CE.detect_staff(a)
    moved = wrong = 0
    for ra, rb in zip(a, b):
        if ra.find('integer[@id="database_table_type"]').get("value") != "1":
            continue
        uid = ra.find('large[@id="db_unique_id"]').get("value")
        prop = CE.rec_prop(ra)
        if uid in staff or prop in ("PErt", "Pacl"):
            continue
        for da, db in zip(ra.iter("date"), rb.iter("date")):
            ya, yb = int(da.get("year")), int(db.get("year"))
            if da.get("id") == "odvl":
                wrong += ya != yb
            elif ya in CE.SENTINELS:
                wrong += ya != yb
            elif prop == "Pcex":
                wrong += yb < ya + 1                       # an expiry may be pushed further out
            elif da.get("id") in ("new_value", "value", "join", "leaving", "left"):
                moved += 1
                wrong += yb not in (ya, ya + 1)            # a first-touch snapshot stays put
    assert moved > 10000 and wrong == 0


# ---------------------------------------------------------------- the state files

def test_status_file():
    rows = list(csv.DictReader(open(STATUS, encoding="utf-8")))
    keys = [(r["file"], r["uid"]) for r in rows]
    assert len(keys) == len(set(keys)), "a record listed twice"
    assert {r["status"] for r in rows} <= COLOURS
    assert all(r["obs"] for r in rows if r["status"] == "dropped"), "a drop always says why"


def test_id_ledger():
    """creator/ids.json: one copy, never regenerated - every id minted once."""
    d = json.load(open(os.path.join(ROOT, "creator", "ids.json"), encoding="utf-8"))
    assert len(d["created"]) == len(set(d["created"]))
    assert set(d["by_key"].values()) <= set(d["created"])
    assert len(set(d["by_key"].values())) == len(d["by_key"])


def test_no_private_data_in_tracked_files():
    """The repo is public: spreadsheet ids live in work/ and memory only."""
    ids_file = os.path.join(ROOT, "work", "squad_sheet_ids.json")
    if not os.path.exists(ids_file):
        pytest.skip("no private id list on this machine")
    ids = set()
    for v in json.load(open(ids_file, encoding="utf-8")).values():
        ids.update([v] if isinstance(v, str) else [x for x in (v.values() if isinstance(v, dict) else v)
                                                    if isinstance(x, str)])
    ids = {i for i in ids if len(i) > 30}
    files = subprocess.run(["git", "ls-files"], cwd=ROOT, capture_output=True, text=True).stdout.split()
    hits = []
    for f in files:
        p = os.path.join(ROOT, f)
        if not os.path.isfile(p) or os.path.getsize(p) > 5_000_000:
            continue
        text = open(p, encoding="utf-8", errors="ignore").read()
        hits += ["%s in %s" % (i[:8], f) for i in ids if i in text]
    assert ids and not hits, hits
