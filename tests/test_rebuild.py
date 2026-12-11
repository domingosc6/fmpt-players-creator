"""Career and spell rebuilding (CLAUDE.md 5c, 5e, 5f): replay of the editor's grid
ops, spells derived from a career, season calendars by nation."""
import xml.etree.ElementTree as ET
import pytest
import clean_import as ci
import convert_edition as CE
import xmlkit as X

WESTHAM, SWANSEA, ATHLETIC, BILBAO_B, FLAMENGO, SEVILLA, OSLO = 1, 2, 3, 4, 5, 6, 7
NATION = {WESTHAM: "England", SWANSEA: "Wales", ATHLETIC: "Spain", BILBAO_B: "Spain", FLAMENGO: "Brazil",
          SEVILLA: "Spain", OSLO: "Norway", 8: "Argentina"}
NAME = {WESTHAM: "West Ham United", SWANSEA: "Swansea City", ATHLETIC: "Athletic Club",
        BILBAO_B: "Bilbao Athletic", FLAMENGO: "Flamengo", SEVILLA: "Sevilla", OSLO: "Valerenga", 8: "Boca"}


def _i(c):
    return int(c) if c is not None else None


class Index:
    """The name index, cut down to what the rebuild asks."""
    def nation(self, c): return NATION.get(_i(c))
    def entry(self, k, c): return {"n": NAME.get(_i(c)), "na": NATION.get(_i(c)), "t": []}
    def club(self, c): return NAME.get(_i(c))
    def is_b_team(self, child, parent): return (_i(child), _i(parent)) == (BILBAO_B, ATHLETIC)
    def parent_of(self, c): return ATHLETIC if _i(c) == BILBAO_B else None


def club_el(dbid):
    e = ET.Element("record", id="value")
    ET.SubElement(e, "unsigned", id="id", value="1952540013")
    ET.SubElement(e, "large", id="Ttea", value=str(dbid * 4294967297))
    return e


def row(year, club, loan=False, order=1):
    r = ci.new_row()
    r.update(year=year, club=club_el(club), onln=loan, yror=order)
    return r


def spells(rows):
    out = []
    for sp in CE.spells_from_career(rows, [], 0, 0, Index()):
        club = _i(ci.club_key(sp["run"]["rows"][0]))
        d = lambda e: None if e is None else tuple(int(x) for x in CE.dtup(e))
        out.append((club, d(sp["join"]), d(sp["left"]), bool(sp["run"].get("loan"))))
    return out


def d(e):
    return None if e is None else tuple(int(x) for x in CE.dtup(e))


# ---------------------------------------------------------------- spells from a career

def test_loan_never_breaks_the_parent_spell():
    """Lampard's season on loan at Swansea sits inside ONE West Ham spell."""
    sp = spells([row(2020, WESTHAM), row(2021, SWANSEA, loan=True), row(2022, WESTHAM), row(2023, WESTHAM)])
    assert [s for s in sp if s[0] == WESTHAM] == [(WESTHAM, (1, 7, 2020), None, False)]
    assert (SWANSEA, (1, 7, 2021), (30, 6, 2022), True) in sp


def test_last_spell_stays_open():
    sp = spells([row(2019, SEVILLA), row(2020, WESTHAM)])
    assert sp[-1][2] is None and sp[0][2] == (1, 7, 2020)


def test_spell_ends_when_the_next_begins():
    """Rooney 31 August, Henry 18 January: a spell ends the day the next starts."""
    sp = spells([row(2018, FLAMENGO), row(2019, WESTHAM)])
    assert sp[0][2] == sp[1][1]


def test_b_team_then_first_team_is_one_club():
    """Julen Guerrero: Bilbao Athletic 2018, then Athletic Club - Athletic's spell
    opens when he joined the B team, the B spell nests inside it."""
    sp = spells([row(2018, BILBAO_B), row(2019, ATHLETIC), row(2020, ATHLETIC)])
    assert (ATHLETIC, (1, 7, 2018), None, False) in sp
    assert (BILBAO_B, (1, 7, 2018), (30, 6, 2019), True) in sp


def test_b_team_across_a_loan_is_still_one_club():
    """Voro: Valencia B, a year on loan, then Valencia - one spell."""
    sp = spells([row(2014, BILBAO_B), row(2015, SWANSEA, loan=True), row(2016, ATHLETIC)])
    assert [s for s in sp if s[0] == ATHLETIC] == [(ATHLETIC, (1, 7, 2014), None, False)]


def test_moves_in_one_season_are_spread_not_collapsed():
    """Petkovic: Red Star, Sevilla and Real Madrid in 1995/96 - Sevilla collapsed to
    1/7 -> 1/7 before the joins were spread across the season, in row order."""
    sp = spells([row(2018, WESTHAM), row(2019, WESTHAM, order=1), row(2019, SWANSEA, order=2),
                 row(2019, ATHLETIC, order=3), row(2020, ATHLETIC)])
    joins = [s[1] for s in sp]
    assert len(set(joins)) == len(joins)                       # no zero-length spell
    assert joins == sorted(joins, key=lambda t: (t[2], t[1], t[0]))
    assert all(s[1] != s[2] for s in sp)


def test_calendar_year_league_dates():
    """Brazil runs 1/1 - 31/12; England 1/7 - 30/6."""
    sp = spells([row(2018, FLAMENGO), row(2019, WESTHAM)])
    assert sp[0][1] == (1, 1, 2018) and sp[1][1] == (1, 7, 2019)


def test_rows_carry_their_spells_dates():
    """The first row of a spell carries the join, the last the leave, the rows
    between neither (Varela's 2022 Sporting row said 30/6/2023 against a spell to 2025)."""
    rows = [row(2018, SEVILLA), row(2019, SEVILLA), row(2020, SEVILLA), row(2021, WESTHAM)]
    spells(rows)
    assert d(rows[0]["join"]) == (1, 7, 2018) and rows[0]["leaving"] is None
    assert rows[1]["join"] is None and rows[1]["leaving"] is None
    assert d(rows[2]["leaving"]) == (1, 7, 2021)


# ---------------------------------------------------------------- calendars

@pytest.mark.parametrize("club,join,leave", [
    (FLAMENGO, (1, 1, 2020), (31, 12, 2020)),
    (OSLO, (1, 1, 2020), (31, 12, 2020)),        # the Nordics: spring to autumn
    (8, (1, 7, 2020), (30, 6, 2021)),            # Argentina's calendar moved: European
    (WESTHAM, (1, 7, 2020), (30, 6, 2021)),
    (999, (1, 7, 2020), (30, 6, 2021)),          # unknown club: European, never moves a right date
])
def test_season_by_nation(club, join, leave):
    s = CE.Seasons(Index())
    assert d(s.join(club, 2020)) == join and d(s.leave(club, 2020)) == leave


def test_calendar_table():
    assert "Brazil" in CE.CALENDAR_YEAR_NATIONS and "Argentina" not in CE.CALENDAR_YEAR_NATIONS
    assert {"Norway", "Sweden", "Finland", "Iceland"} <= CE.CALENDAR_YEAR_NATIONS


@pytest.mark.parametrize("dmy,ok", [((0, 0, 2016), False), ((15, 0, 2016), False), ((31, 8, 2016), True)])
def test_year_only_date_is_not_a_date(dmy, ok):
    """0/0/YYYY does not round-trip; a month of 0 is the same (Manuel Barbosa)."""
    e = ET.Element("date", id="join", day=str(dmy[0]), month=str(dmy[1]), year=str(dmy[2]))
    assert bool(CE.usable_date(e)) is ok


# ---------------------------------------------------------------- the editor's replay

def plhs(c):
    return [r for r in c.recs]


def test_op_citing_a_missing_row_is_lost():
    """The editor resolves each op's snapshot to the FIRST row that fits; one that
    fits none is dropped silently (how Jair Rosa Pinto lost every Date Left)."""
    c = X.Changes(); P = 5
    c.row(P, "Plhs", 2010, 1, apps=10, gols=1)
    c.grid_op(P, "Plhs", 1, "apps", 99, {"year": 2005, "apps": 10, "gols": 1})
    assert [(r["year"], r["apps"]) for r in ci.replay(c.recs)] == [(2010, 10)]


def test_delete_and_later_edit_land():
    c = X.Changes(); P = 5
    c.row(P, "Plhs", 2010, 1, apps=10, gols=1)
    c.row(P, "Plhs", 2011, 2, apps=20, gols=2)
    c.grid_op(P, "Plhs", 1, "gols", 3, {"year": 2011, "apps": 20, "gols": 2, "team": 2})
    c.grid_op(P, "Plhs", 2, olvl={"year": 2010, "apps": 10, "gols": 1, "team": 1})
    assert [(r["year"], r["apps"], r["gols"]) for r in ci.replay(c.recs)] == [(2011, 20, 3)]


def test_clear_wipes_the_grid():
    """lsop 3 is the editor's Clear: the author retypes the career (Phil Neal)."""
    c = X.Changes(); P = 5
    c.row(P, "Plhs", 2010, 1, apps=10)
    c.grid_op(P, "Plhs", 3)
    c.row(P, "Plhs", 2015, 2, apps=5)
    assert [r["year"] for r in ci.replay(c.recs)] == [2015]


def test_a_recorded_zero_is_a_season_a_blank_is_not():
    """Empty = no apps/goals recorded; a 0/0 is a real season (youth flag rule)."""
    r = ci.new_row()
    assert r["apps"] == 0 and r["gols"] == 0 and r["_set"] == set()
