"""The repairs settled from the probe of the 29 countries (user, 2026-12-15)."""
import random
from collections import Counter

import pytest

try:
    import fm27_repair as R
except Exception as e:                      # needs the FM install: data layer only
    pytest.skip("fm27_repair not importable here: %s" % e, allow_module_level=True)

EURO = lambda k: False                                          # noqa: E731
CAL = lambda k: True                                            # noqa: E731
SAME = lambda a, b: a == b                                      # noqa: E731
JUVENTUS, AJAX, WEST_HAM, LEEDS, UNITED = 1, 2, 3, 4, 5


def test_open_spell_follows_the_club():
    """Van der Sar: the file moved him to Ajax and left Juventus open."""
    spells = [{"club": AJAX, "join": (1, 7, 2017), "left": (30, 6, 2026)},
              {"club": JUVENTUS, "join": (1, 7, 2026), "left": None}]
    got, notes = R.one_open_spell(spells, [(y, AJAX) for y in range(2017, 2026)], AJAX, SAME, EURO)
    assert got == [{"club": AJAX, "join": (1, 7, 2017), "left": None}]
    assert spells[0]["left"] == (30, 6, 2026) and notes


def test_open_spell_he_played_in_is_closed_not_removed():
    """Ferdinand: West Ham never got its leave date."""
    spells = [{"club": WEST_HAM, "join": (1, 7, 2014), "left": None},
              {"club": LEEDS, "join": (1, 7, 2019), "left": (22, 7, 2022)},
              {"club": UNITED, "join": (22, 7, 2022), "left": None}]
    rows = [(2014, WEST_HAM), (2018, WEST_HAM), (2019, LEEDS), (2022, UNITED)]
    got, _ = R.one_open_spell(spells, rows, UNITED, SAME, EURO)
    assert [s["left"] for s in got] == [(1, 7, 2019), (22, 7, 2022), None]


def test_a_club_he_was_moved_to_gets_a_spell():
    spells = [{"club": LEEDS, "join": (1, 7, 2020), "left": None}]
    got, _ = R.one_open_spell(spells, [(2020, LEEDS), (2025, LEEDS)], UNITED, SAME, EURO)
    assert got == [{"club": LEEDS, "join": (1, 7, 2020), "left": (1, 7, 2026)},
                   {"club": UNITED, "join": (1, 7, 2026), "left": None}]


def test_a_club_he_already_played_at_opens_at_his_first_season_there():
    """Henri Michel: seasons at Nantes, no Nantes spell."""
    got, _ = R.one_open_spell([{"club": LEEDS, "join": (1, 7, 2015), "left": (30, 6, 2017)}],
                              [(2015, LEEDS)] + [(y, UNITED) for y in range(2017, 2026)], UNITED, SAME, EURO)
    assert got[-1] == {"club": UNITED, "join": (1, 7, 2017), "left": None}


def test_a_spell_is_closed_when_his_career_cannot_be_read():
    """Orsolini: his rows are the database's own, so Ascoli must not vanish."""
    got, _ = R.one_open_spell([{"club": LEEDS, "join": (1, 7, 2015), "left": None}], [], UNITED, SAME, EURO)
    assert got[0] == {"club": LEEDS, "join": (1, 7, 2015), "left": (1, 7, 2026)}


def test_right_spells_are_left_alone():
    spells = [{"club": LEEDS, "join": (1, 7, 2020), "left": (1, 7, 2024)},
              {"club": UNITED, "join": (1, 7, 2024), "left": None}]
    assert R.one_open_spell(spells, [], UNITED, SAME, EURO) == (spells, [])


def test_contract_that_ends_at_once_is_drawn_again():
    """Casco (31/12/2026), Simplicio (2038) and Francescoli (none)."""
    for expires in ((31, 12, 2026), (30, 6, 2038), None):
        signed, end = R.contract_dates((1, 1, 2024), None, expires, True, random.Random(1))
        assert end[:2] == (31, 12) and 2027 <= end[2] <= 2029
        assert R.D((1, 1, 2024)) <= R.D(signed) <= R.DAY


def test_contract_the_file_gives_stands():
    """Tevez: right dates, only written before the club."""
    got = R.contract_dates((1, 7, 2024), (5, 8, 2025), (30, 6, 2029), False, random.Random(1))
    assert got == ((5, 8, 2025), (30, 6, 2029))


@pytest.mark.parametrize("was,now", [("AdrianoLeite", "Adriano Leite"), ("CésarSánchez", "César Sánchez"),
                                     ("LuaLua", "LuaLua"), ("McManaman", "McManaman"), ("De Jong", "De Jong"),
                                     ("Alex RogérioGarcia Oliveira", "Alex Rogério Garcia Oliveira")])
def test_glued_names(was, now):
    assert R.split_glued(was) == now


def test_age_on_the_first_day():
    assert R.age((1, 7, 2005)) == 21
    assert R.age((2, 7, 2005)) == 20


def test_division_needs_a_clear_majority():
    votes = {1: Counter({10: 4, 11: 1}), 2: Counter({10: 2}), 3: Counter({10: 3, 11: 3})}
    assert [R.usual_division(votes, k) for k in (1, 2, 3, 9)] == [10, None, None, None]


def test_youth_club_counts_the_b_team_as_the_club():
    """Adriano: two youth seasons at Flamengo are enough when nothing has three."""
    rows = [(2015, 7, True), (2016, 70, True), (2016, 8, True), (2018, 9, False)]
    assert R.youth_club(rows, {70: 7}.get) == 7
    assert R.youth_club([(2018, 9, False)], {}.get) is None


def test_spells_of_a_typed_career():
    rows = [(2018, 1, False), (2019, 1, False), (2020, 2, True), (2021, 1, False), (2022, 3, False), (2025, 3, False)]
    assert R.spells_of(rows, EURO) == [
        {"club": 1, "join": (1, 7, 2018), "left": (1, 7, 2022)},
        {"club": 2, "join": (1, 7, 2020), "left": (30, 6, 2021)},
        {"club": 3, "join": (1, 7, 2022), "left": None}]


def test_club_goes_before_the_type_change():
    """Sagna: on a women's team's staff in FM27, so the editor refused to make him a
    player until his club was set, and dropped every attribute (user, 2026-12-17)."""
    rng = random.Random(1)
    uid = "36206703162728910"

    def club(k):
        return R.build.ref_op(uid, "Pcti", R.build.team_ref(k), "Ttea", rng)
    made, pace = R.rlr.type_change(int(uid), rng), R.build.int_op(uid, "PDpc", 15, rng)
    first, last = club(769), club(824)
    assert R.club_before_type([made, pace, first, last]) == [last, made]
    assert R.club_before_type([made, pace]) == []
    assert R.club_before_type([pace, last]) == []


def test_calendar_year_club_cannot_be_joined_next_january():
    """Modesto Bria: his 2026 row is at Flamengo, the spell there opened on 1/1/2027. A
    January move still belongs to the season being played at a European club."""
    spells = [{"club": LEEDS, "join": (1, 1, 2023), "left": (31, 12, 2025)},
              {"club": UNITED, "join": (1, 1, 2027), "left": None}]
    rows = [(2025, LEEDS), (2026, UNITED)]
    assert R.one_open_spell(spells, rows, UNITED, SAME, CAL)[0][-1]["join"] == (1, 1, 2026)
    assert R.one_open_spell(spells, rows, UNITED, SAME, EURO)[0][-1]["join"] == (1, 1, 2027)


def test_career_decisions_end_with_the_last_season_played():
    import glob
    import json
    for p in glob.glob(R.os.path.join(R.ROOT, "legends", "*_decisions.json")):
        with open(p, encoding="utf-8") as fh:
            dec = json.load(fh)
        for u, car in dec.get("career", {}).items():
            years = [r[0] for r in car["rows"]]
            assert years == sorted(years) and years[-1] == R.SEASON - 1, (p, u)
