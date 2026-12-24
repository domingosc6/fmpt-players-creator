"""Named legends whose outcome the user checked (in the editor or in the probe) -
the real FM27 files must keep saying the same. Skipped where the files are not on
this machine. Add a row whenever a fix is approved."""
import csv
import functools
import pytest
import xmlkit as X
from conftest import STATUS, FM26_DIR, fm27_file, need
import os

pytestmark = pytest.mark.data


@functools.lru_cache(None)
def status():
    need(STATUS)
    return {(r["file"], r["uid"]): r for r in csv.DictReader(open(STATUS, encoding="utf-8"))}


@functools.lru_cache(None)
def changes(country):
    """{uid: [(prop, record), ...]} of one FM27 file."""
    out = {}
    for u, p, r in X.load(need(fm27_file(country))):
        out.setdefault(u, []).append((p, r))
    return out


def st(country, uid):
    r = status().get((country, uid))
    assert r, "%s %s not in the status file" % (country, uid)
    return r


def nv(rec):
    e = rec.find('*[@id="new_value"]')
    return None if e is None else e.get("value")


# (country, uid, who, status, words the obs must hold)
STATUSES = [
    ("Spain", "3539220556452583", "Victor Valdes: an FM16 pass moved him; back to Barcelona", "purple",
     "club set back to Barcelona"),
    ("Spain", "3386454458704618794", "Joaquim Rife, not Joaquin of Betis (user's set)", "green", "PA 149 -> -8"),
    ("Spain", "288692222642201612", "Fabian, dropped everywhere", "dropped", "removed by you"),
    ("Italy", "288692222642201612", "Fabian, dropped everywhere", "dropped", "removed by you"),
    ("Spain", "1759101851966012858", "Rivera's created twin goes, the real record stays", "dropped", "removed by you"),
    ("Spain", "18086661338448313", "Rivera's real record", "purple", "profile from FM16"),
    ("Spain", "8590841772697505043", "Samu Aghehowa is Portugal's", "dropped", "belong in the Portugal file"),
    ("Spain", "288816871183095146", "Abel Ruiz is Portugal's", "dropped", "belong in the Portugal file"),
    ("England", "120718121830768766", "Marcus Edwards is Portugal's", "dropped", "belong in the Portugal file"),
    ("Portugal", "120718121830768766", "Marcus Edwards kept in Portugal", "green", ""),
    ("Portugal", "159215807794357743", "Sydney van Hooijdonk kept in Portugal", "green", ""),
    ("England", "124559325832840716", "Fabian Delph: staff in FM27, made a player", "green", "made a player first"),
    ("Portugal", "236283996597089035", "Edgar Costa: attributes from FM24", "blue", "positions from FM24"),
    ("Spain", "287806544550985351", "Iborra: height from FM24", "blue", "height 190 (FM24)"),
    ("Portugal", "236511561144353283", "Goncalo Pedro: no attributes anywhere, stays staff", "green", "left as staff"),
    ("Spain", "287810985547170449", "Diego Llorente: Clear-only career, DOB moved +8", "green", "moved +8"),
]


@pytest.mark.parametrize("country,uid,who,want,words", STATUSES, ids=[s[2] for s in STATUSES])
def test_status(country, uid, who, want, words):
    r = st(country, uid)
    assert r["status"] == want
    assert words in r["obs"]


DROPPED = [("Spain", "288692222642201612"), ("Italy", "288692222642201612"), ("Spain", "1759101851966012858"),
           ("Spain", "8590841772697505043"), ("England", "120718121830768766"),
           ("England", "476093853998563197"), ("England", "696295014701628806"), ("Italy", "2572196258394045759")]


@pytest.mark.parametrize("country,uid", DROPPED)
def test_dropped_means_no_change_left(country, uid):
    """'Every change dropped' - not one stray change may survive in the file."""
    assert uid not in changes(country)


def test_valdes_club_is_barcelona():
    clubs = [r for p, r in changes("Spain")["3539220556452583"] if p == "Pcti"]
    assert clubs and [e.get("value") for e in clubs[-1].iter() if e.get("id") in ("DBID", "Ttea")][-1] in (
        "1708", str(1708 * 4294967297))


def test_corona_stays_at_almeria():
    """The file had moved him to the dummy club on 1/7/2026; the user named UD Almeria (2026-12-22),
    where his 2025/26 season already was: that spell stays open and no dummy club is left."""
    import clean_import as ci
    cs = changes("Spain")["3491043908282134"]
    ids = lambda r: [e.get("value") for e in r.iter() if e.get("id") == "Ttea"]
    assert ids([r for p, r in cs if p == "Pcti"][-1]) == ["1661"]
    assert not any("2000005223" in ids(r) for _, r in cs)
    last = ci.replay([r for p, r in cs if p == "Plhs"])[-1]
    assert last["year"] == 2025 and last["apps"] == 40


@pytest.mark.parametrize("country,uid", [("England", "124559325832840716"), ("Portugal", "236283996597089035"),
                                         ("Spain", "287806544550985351")])
def test_staff_made_player_type_change_comes_first(country, uid):
    """FM27 has him as a non-player: the type change goes at the head of his
    changes, then the retirement clear, so his attribute edits land (Gabi)."""
    cs = changes(country)[uid]
    assert cs[0][0] == "Ptyp" and nv(cs[0][1]) == "2"
    assert "PErt" in [p for p, _ in cs[:3]]


def test_staff_with_no_attributes_stays_staff():
    cs = changes("Portugal").get("236511561144353283", [])
    assert not any(p == "Ptyp" and nv(r) == "2" for p, r in cs)


def test_pedroto_staff_moved_one_year():
    """Created in FM24, moved +1 in FM26: the last date of birth decides, +1."""
    src = os.path.join(FM26_DIR, "FMPT Legends - Portugal - Squads.xml")
    a = [X.dates(r, "new_value")[0] for u, p, r in X.load(need(src)) if u == "976196259647110603" and p == "Pdob"]
    b = [X.dates(r, "new_value")[0] for p, r in changes("Portugal")["976196259647110603"] if p == "Pdob"]
    assert a and b and b[-1] == a[-1][:2] + (a[-1][2] + 1,)


def test_kept_legends_still_have_their_changes():
    for country, uid in [("Portugal", "159215807794357743"), ("Spain", "18086661338448313"),
                         ("Italy", "883954140297461171"), ("Spain", "31966191756087573")]:
        assert len(changes(country).get(uid, [])) > 10, (country, uid)


SHIFTED = [("France", "2955651952279862657", "Daniel Bravo, Nice 1980-1983"),
           ("Italy", "2709784036777819071", "Klas Ingesson, Bari to 1996/97"),
           ("Italy", "2162718452965080162", "Fabio Simplicio, Palermo to 2007/08")]


@pytest.mark.parametrize("country,uid,who", SHIFTED, ids=[s[2] for s in SHIFTED])
def test_built_ahead_moved_back(country, uid, who):
    """Built for FM28/FM29, moved back by the user's shift decision (2026-12-11):
    the last played season is 2025 at the latest and nothing reaches past 2026."""
    import clean_import as ci
    rows = ci.replay([r for p, r in changes(country)[uid] if p == "Plhs"])
    played = [r["year"] for r in rows if r["apps"]]
    assert max(r["year"] for r in rows) <= 2026 and max(played) <= 2025


@pytest.mark.parametrize("country,uid", [("France", "82578210937987186"), ("France", "15047031377982770"),
                                         ("Germany", "3865474343678354062")],
                         ids=["Jorge", "Ouaddou", "Lars Bender"])
def test_removed_by_the_repair(country, uid):
    """The user's decision of 2026-12-15: every change out. It replaces the 2026-12-11
    decision that had moved Jorge's career and birth date."""
    assert uid not in changes(country)


@pytest.mark.parametrize("country,uid", [("France", "36206703162728910"), ("England", "21939109564903809")],
                         ids=["Sagna", "Tyrone Mears"])
def test_womens_team_staff_get_the_club_first(country, uid):
    """Checked in the editor by the user, 2026-12-17: club, then player, then the rest."""
    props = [p for p, r in changes(country)[uid]]
    assert props[:2] == ["Pcti", "Ptyp"] and props.count("Pcti") == props.count("Ptyp") == 1


def test_denilson_birth_date_fits_his_career():
    """Betis at 20, as in 1998 (user, 2026-12-17)."""
    dobs = [X.dates(r, "new_value")[0] for p, r in changes("Spain")["1284785429235268940"] if p == "Pdob"]
    assert dobs and set(dobs) == {(24, 8, 2005)}


def test_joel_obi_potential_is_the_users():
    """-75, asked for by name, not the youth rule's -4 (user, 2026-12-22)."""
    pas = [r.find('*[@id="new_value"]').get("value")
           for p, r in changes("Italy")["184721282109031175"] if p in ("PPAB", "PPAR")]
    assert pas and pas[-1] == "-75"


def test_jozsef_varga_is_one_record_in_the_right_years():
    """His nameless second copy is gone and his own career runs 2017-2025, not
    2009-2017, with the birth date moved along (user, 2026-12-24)."""
    hungary = changes("Hungary")
    assert "2965288866667985872" not in hungary
    his = hungary["210677364784004153"]
    assert [X.dates(r, "new_value")[0] for p, r in his if p == "Pdob"] == [(9, 10, 1997)]
    years = [int(e.get("value")) for p, r in his if p == "Plhs" for e in r.iter("integer") if e.get("id") == "year"]
    assert years == list(range(2017, 2026))
