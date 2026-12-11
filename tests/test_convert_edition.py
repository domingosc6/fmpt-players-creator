"""The FM26 -> FM27 conversion (CLAUDE.md 3, 5, 5g): convert_edition.py with
--offset 1 --from-season 2025. What moves one year, what never moves."""
import pytest
import convert_edition as CE
import xmlkit as X

P = 3299280113695505917          # a created player
REAL = 7 * 4294967297            # a real database record (DBID 7)
STAFF = 3299280113695500001      # a created non-player


def run(tmp_path, c, staff_by_edition=True, offset=1, from_season=2025, shift_staff=False):
    src, out = tmp_path / "in.xml", tmp_path / "out.xml"
    c.write(str(src))
    CE.convert(str(src), str(out), offset, shift_staff, False, None, "all", False, False, False, None,
               from_season, staff_by_edition)
    return X.load(str(out))


def one(recs, uid, prop):
    got = [r for u, p, r in recs if u == str(uid) and p == prop]
    assert got, "no %s on %s" % (prop, uid)
    return got


def nv_date(rec):
    return X.dates(rec, "new_value")[0]


# ---------------------------------------------------------------- top-level dates

@pytest.mark.parametrize("prop", ["Pdob", "Pcjd", "Pcsd", "PCNj", "PLsd", "Pcex"])
def test_person_dates_move_one_year(tmp_path, prop):
    c = X.Changes(); c.addr(P)
    c.set_date(P, prop, 15, 8, 2027 if prop == "Pcex" else 2001)
    rec = one(run(tmp_path, c), P, prop)[0]
    assert nv_date(rec) == (15, 8, 2028 if prop == "Pcex" else 2002)


def test_old_value_is_never_moved(tmp_path):
    c = X.Changes(); c.addr(P)
    c.set_date(P, "Pdob", 27, 3, 2000, old=(4, 4, 1995))
    rec = one(run(tmp_path, c), P, "Pdob")[0]
    assert X.dates(rec, "odvl") == [(4, 4, 1995)]


def test_real_record_dob_moves_too(tmp_path):
    c = X.Changes()
    c.set_date(REAL, "Pdob", 2, 2, 1990, old=(2, 2, 1980))
    rec = one(run(tmp_path, c), REAL, "Pdob")[0]
    assert nv_date(rec) == (2, 2, 1991) and X.dates(rec, "odvl") == [(2, 2, 1980)]


def test_leap_day_clamps_to_the_28th(tmp_path):
    """Denis Law's 29/2 leave date: 2029 has no 29 February, the editor would blank it."""
    c = X.Changes(); c.addr(P)
    c.set_date(P, "PLed", 29, 2, 2028)
    assert nv_date(one(run(tmp_path, c), P, "PLed")[0]) == (28, 2, 2029)


def test_leap_day_kept_when_target_is_leap(tmp_path):
    c = X.Changes(); c.addr(P)
    c.set_date(P, "PLed", 29, 2, 2027)       # not a real date in 2027 either, but 2028 is leap
    assert nv_date(one(run(tmp_path, c), P, "PLed")[0]) == (29, 2, 2028)


@pytest.mark.parametrize("year", [198, 201, 0, 1900, 2100])
def test_sentinel_and_typo_years_never_move(tmp_path, year):
    """Year 0 is FM's unset date, 198 / 201 are the author's typos (a digit lost),
    1900 is empty, 2100 an old artefact: shifting them only makes another bad date."""
    c = X.Changes(); c.addr(P)
    c.set_date(P, "Pdob", 1, 1, year)
    assert nv_date(one(run(tmp_path, c), P, "Pdob")[0])[2] == year


def test_expiry_that_would_free_him_is_pushed_out(tmp_path):
    """An expiry landing on or before the new season would make him a free agent at
    load: pushed to the end of a season 2-5 years away, day and month kept."""
    c = X.Changes(); c.addr(P)
    c.set_date(P, "Pdob", 1, 1, 1998)
    c.set_date(P, "Pcex", 30, 6, 2025)
    d = nv_date(one(run(tmp_path, c), P, "Pcex")[-1])
    assert d[:2] == (30, 6) and 2028 <= d[2] <= 2031


# ---------------------------------------------------------------- what never moves

def test_retirements_and_honours_never_move(tmp_path):
    c = X.Changes(); c.addr(P)
    c.grid_op(P, "PErt", 1, "year", 2010, {"year": 2010})
    c.grid_op(P, "Pacl", 2, olvl={"year": 2017})
    recs = run(tmp_path, c)
    assert [e.get("value") for e in one(recs, P, "PErt")[0].iter("integer") if e.get("id") in ("value", "year")] \
        == ["2010", "2010"]
    assert [e.get("value") for e in one(recs, P, "Pacl")[0].iter("integer") if e.get("id") == "year"] == ["2017"]


def test_club_records_never_move(tmp_path):
    """Table 3 is clubs: a club's founding date is not a career."""
    c = X.Changes()
    r = c.set_date(1487 * 4294967297, "Tfnd", 1, 1, 1904)
    r.find('integer[@id="database_table_type"]').set("value", "3")
    rec = [r for u, p, r in run(tmp_path, c) if p == "Tfnd"][0]
    assert nv_date(rec) == (1, 1, 1904)


def test_nothing_added_or_lost(tmp_path):
    c = X.Changes(); c.addr(P)
    c.set_date(P, "Pdob", 27, 3, 2000)
    c.row(P, "Plhs", 2023, 1487, join=(1, 7, 2023), apps=30, gols=5)
    c.row(P, "Pnph", 0, 1487, join=(1, 7, 2023))
    n = len(c.recs)
    assert len(run(tmp_path, c)) == n


# ---------------------------------------------------------------- history grids

def grid_values(recs, uid, prop):
    """(lsop, new value, olvl year) per op."""
    out = []
    for r in one(recs, uid, prop):
        nv = r.find('*[@id="new_value"]')
        ls = nv.find('integer[@id="lsop"]')
        val = next((e for e in nv if e.get("id") == "value"), None)
        v = None if val is None else (
            (int(val.get("day")), int(val.get("month")), int(val.get("year"))) if val.tag == "date" else val.get("value"))
        oy = nv.find('record[@id="olvl"]/integer[@id="year"]')
        out.append((ls.get("value") if ls is not None else None, v, None if oy is None else int(oy.get("value"))))
    return out


def test_playing_history_years_and_dates_move(tmp_path):
    c = X.Changes(); c.addr(P)
    c.row(P, "Plhs", 2024, 1487, join=(1, 7, 2024), leave=(30, 6, 2025), apps=30, gols=5)
    vals = grid_values(run(tmp_path, c), P, "Plhs")
    assert ("1", "2025", 1900) in vals                     # year 2024 -> 2025; blank row cites 1900
    assert ("1", (1, 7, 2025), 2025) in vals               # join moved, chain ref to 2024 moved too
    assert ("1", (30, 6, 2026), 2025) in vals              # leave moved
    assert ("1", "30", 2025) in vals                       # apps untouched, row found by its new year


def test_chain_refs_move_but_first_touch_refs_do_not(tmp_path):
    """The ordered-produced rule (CLAUDE.md 5): a delete of a database row cites the
    row as the DATABASE holds it - never shifted; a later op citing a value an
    earlier op wrote is shifted, or the editor finds no row and drops it."""
    c = X.Changes()
    c.grid_op(REAL, "Plhs", 2, olvl={"year": 2010, "apps": 12})          # first touch: real row
    c.grid_op(REAL, "Plhs", 1, "year", 2015, {"year": 2011, "apps": 20})  # first touch: relabel
    c.grid_op(REAL, "Plhs", 1, "apps", 21, {"year": 2015, "apps": 20})    # chain: cites 2015
    vals = grid_values(run(tmp_path, c), REAL, "Plhs")
    assert vals[0] == ("2", None, 2010)
    assert vals[1] == ("1", "2016", 2011)
    assert vals[2] == ("1", "21", 2016)


def test_club_spells_move(tmp_path):
    c = X.Changes(); c.addr(P)
    c.row(P, "Pnph", 0, 1487, join=(1, 7, 2019), leave=(30, 6, 2023))
    vals = grid_values(run(tmp_path, c), P, "Pnph")
    assert ("1", (1, 7, 2020), 0) in vals and ("1", (30, 6, 2024), 0) in vals


def test_whole_grid_write_moves(tmp_path):
    """The FM26 editor's bulk add writes a whole grid as one list - not shifted
    before 2026-11-13 (175 Portugal histories, 150 spell grids)."""
    c = X.Changes(); c.addr(P)
    c.grid_list(P, "Pnph", [{"team": 1487, "join": (1, 7, 1989), "left": (30, 6, 1992), "tjob": 11},
                            {"team": 1488, "join": (29, 2, 1992), "tjob": 11}])
    c.grid_list(P, "Plhs", [{"team": 1487, "year": 1990, "join": (1, 7, 1990)}, {"team": 1487, "year": 1900}])
    recs = run(tmp_path, c)
    spells = one(recs, P, "Pnph")[0]
    assert X.dates(spells, "join") == [(1, 7, 1990), (28, 2, 1993)] and X.dates(spells, "left") == [(30, 6, 1993)]
    hist = one(recs, P, "Plhs")[0]
    assert [int(e.get("value")) for e in hist.iter("integer") if e.get("id") == "year"] == [1991, 1900]


def test_cleared_grid_rewritten_moves_whole(tmp_path):
    """A Clear (lsop 3) carries no snapshot; every row written after it moves."""
    c = X.Changes(); c.addr(P)
    c.grid_op(P, "Plhs", 3)
    c.row(P, "Plhs", 2020, 1487, apps=10)
    c.row(P, "Plhs", 2021, 1488, apps=11)
    years = [v for ls, v, _ in grid_values(run(tmp_path, c), P, "Plhs") if v in ("2021", "2022")]
    assert years == ["2021", "2022"]


# ---------------------------------------------------------------- staff

def staff(c, build):
    c.addr(STAFF, dcty=1, build=build)
    c.set_date(STAFF, "Pdob", 5, 5, 1960, build=build)
    c.row(STAFF, "Pnph", 0, 1487, join=(1, 7, 2014), build=build)


@pytest.mark.parametrize("build,expected", [(3733, 1961), (3569, 1963), (2469, 1970)])
def test_staff_shift_by_the_edition_that_wrote_them(tmp_path, build, expected):
    """FM26 +1, FM24 +3, FM17 +10: staff were never moved by an earlier conversion."""
    c = X.Changes(); staff(c, build)
    assert nv_date(one(run(tmp_path, c), STAFF, "Pdob")[0])[2] == expected


def test_staff_follow_the_last_date_of_birth_not_the_majority(tmp_path):
    """CUF Barreiro managers: created in FM15, moved in FM16 and FM17 - the last date
    of birth (FM17, +10) is right, the majority (FM15, +12) two years too many."""
    c = X.Changes()
    c.addr(STAFF, dcty=1, build=2281)
    for _ in range(5):
        c.set_string(STAFF, "Pfna", "Manuel", build=2281)
    c.set_date(STAFF, "Pdob", 5, 5, 1983, build=2281)
    c.set_date(STAFF, "Pdob", 5, 5, 1985, build=2469)
    assert nv_date(one(run(tmp_path, c), STAFF, "Pdob")[-1])[2] == 1995


def test_plain_offset_never_moves_staff(tmp_path):
    """Plain --offset used to shift staff silently."""
    c = X.Changes(); staff(c, 3733)
    recs = run(tmp_path, c, staff_by_edition=False)
    assert nv_date(one(recs, STAFF, "Pdob")[0])[2] == 1960


# ---------------------------------------------------------------- small helpers

@pytest.mark.parametrize("build,ed", [(2281, 15), (2469, 17), (3569, 24), (3733, 26), (3740, 26), (2470, 17)])
def test_edition_of_a_build(build, ed):
    assert CE.edition_number(build) == ed


def test_fourcc_round_trip():
    assert CE.fourcc(X.fourcc("Pdob")) == "Pdob" and CE.prop_id("Plhs") == X.fourcc("Plhs")
