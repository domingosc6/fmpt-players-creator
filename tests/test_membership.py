"""Who stays in an FM27 file and which Comparativo row is his (CLAUDE.md 5h, 5j;
scripts/fm27_membership.py). Every case is a bug we fixed or a rule the user set."""
import pytest
import fm27_fix as F
import fm27_membership as M
from clubs_fake import same, family, CLUBS_M

# ---------------------------------------------------------------- names

@pytest.mark.parametrize("a,b,tier", [
    ("Pepe", "Pepe", 4),
    ("Frøholdt", "Froholdt", 3),                 # special letters folded
    ("Virgílio", "Virgílio Mendes", 2),          # one name's words inside the other's
    ("Marcus Abraham", "Abraham Marcus", 2),     # words reordered
    ("Djukic", "Đukić", 3),                      # Đ written D or Dj (2026-12-09)
    ("Paulo Silva", "Paulo Sousa", 0),
])
def test_name_tier(a, b, tier):
    assert M.name_tier(a, b) == tier


SAME_PLAYER = [("Johan Cruijff", "Johan Cruyff"), ("Dirk Kuijt", "Dirk Kuyt"), ("Ed de Goeij", "Ed de Goey"),
               ("Roberto Rivellino", "Rivelino"), ("Olexandr Shovkovskyi", "Oleksandr Shovkovskiy"),
               ("Maxym Shatskykh", "Maksim Shatskikh"), ("Coen Mouljin", "Coen Moulijn"),
               ("Alexey Berezutskiy", "Aleksei Berezutski"), ("Tesourinha", 'Osmar Barcellos "Tesourinha"'),
               ("Dimitris Kourmpelis", "Dimitris Kourbelis")]
NOT_SAME = [("João Pinto", "João Pinho"), ("Aleksandrs Starkovs", "Aleksandrs Isakovs"),
            ("Tomislav Sokota", "Tomislav Butina"), ("Nicolas Douchez", "Nicolas Dieuze"),
            ("Paulo Silva", "Paulo Sousa"), ("Ricardo Costa", "Ricardo Rocha"), ("Rui Costa", "Rui Cosme"),
            ("Iago Borduchi", "Tiago Ilori"), ("Jorge Silva", "Jorge Sousa")]


@pytest.mark.parametrize("a,b", SAME_PLAYER)
def test_near_spelling_is_the_same_player(a, b):
    """User, 2026-12-11: a near spelling counts at the same club."""
    assert M.near_name(a, b) and M.near_name(b, a)


@pytest.mark.parametrize("a,b", NOT_SAME)
def test_near_spelling_never_joins_two_players(a, b):
    assert not M.near_name(a, b)


def test_name_rule_prefers_common_name():
    assert M.rule_name({"Pcna": "Tinaia", "Pfna": "Mario", "Psna": "Silva"}, "x") == "Tinaia"
    assert M.rule_name({"Pfna": "Mario", "Psna": "Silva", "Pfln": "Mario Jorge Silva"}, "x") == "Mario Silva"
    assert M.rule_name({"Pfln": "Mario Jorge Silva"}, "x") == "Mario Jorge Silva"
    assert M.rule_name({}, "fallback") == "fallback"


# ---------------------------------------------------------------- clubs as text

SAME_CLUB = [("FC Copenhaga", 505), ("Torpedo Moskva", 130498), ("Krylya Sovetov", 1523),
             ("Djurgaardens IF", 1787), ("Milwall", 686), ("Tirol Innsbruck [Wacker Innsbruck]", 5603779),
             ("S.P.A.L.", 2220), ("HB Tórshavn", 805), ("Real Mallorca", 1726), ("AFC Ajax", 992),
             ("U. Leiria", 1493), ("FC Porto", 1478), ("Bayern Munique", 915)]
OTHER_CLUB = [("FC Porto", 2386),          # "FCP" began Pacos de Ferreira's "FCPF" (Vitor at Pacos)
              ("Porto", 2383),             # began Rio Ave's hashtag "PorTodosVencer"
              ("Sporting", 1476),          # Sporting's "Leoes" began Maritimo's "LeoesdaMadeira"
              ("FC Porto Lausanne", 1478), ("A. Madrid", 1736), ("R. Madrid", 1687),
              ("Real Madrid", 1687),
              pytest.param("Lausanne-Sport", 13108130, marks=pytest.mark.xfail(
                  reason="known: 'sport' is a generic word, so Lausanne-Sport reads as any Lausanne club"))]


@pytest.mark.parametrize("text,cid", SAME_CLUB)
def test_sheet_club_names_the_club(text, cid):
    assert same(text, cid)


@pytest.mark.parametrize("text,cid", OTHER_CLUB)
def test_sheet_club_never_names_another(text, cid):
    assert not same(text, cid)


# ---------------------------------------------------------------- clubs as ids

@pytest.mark.parametrize("a,b,one", [
    (1473, 2000030636, True),      # old Estrela da Amadora = the SAD
    (1478, 98043499, False),       # FC Porto is not FC Porto Lausanne
    (1687, 1736, False),           # A. Madrid / R. Madrid: two initials, two clubs
    (1478, 2386, False),
    (1489, 1476, False),
    (1736, 1736 * 4294967297, True),   # one club, two id kinds
])
def test_club_family(a, b, one):
    assert family(a, b) is one


def test_aliases_from_the_file():
    """AVS Futebol SAD = Desp. Aves: no shared word, a hand alias."""
    assert F.club_family(2000263090, 1472, None)


# ---------------------------------------------------------------- ids, PA

@pytest.mark.parametrize("x,dbid", [(2000030636, 2000030636), (2000030636 * 4294967297, 2000030636),
                                    (1478, 1478), (1478 * 4294967297, 1478)])
def test_as_dbid(x, dbid):
    """Divide only at 2^32 or above: the old 10^8 cut turned new DBIDs into 0."""
    assert F.as_dbid(x) == dbid


@pytest.mark.parametrize("a,b,ok", [(140, 150, True), (140, 151, False), (145, -8, True), (125, -8, True),
                                    (119, -8, False), (-8, -85, True), (-8, -9, False), (None, 150, True)])
def test_pa_within_ten(a, b, ok):
    assert M.pa_ok(a, b) is ok


@pytest.mark.parametrize("pa,code", [(149, -8), (137, -75), (160, -85), (200, -10), (20, -15), (12, -1)])
def test_negative_pa(pa, code):
    """Luis Alberto 149 -> -8, Franz Swoboda 137 -> -75, Horst Nemec 160 -> -85."""
    assert F.negative_pa(pa) == code


# ---------------------------------------------------------------- the decision

def legend(name, club, ca=150, pa=155, dob=(1, 1, 1980), protected=False, fm24=False, **kw):
    L = dict(name=name, club=club, loan=None, ca=ca, pa=pa, dob=dob, protected=protected, fm24=fm24,
             slots=set(), nation=None, nation_terms=set(), groups=set())
    L.update(kw)
    return L


def sheet(name, club, youth=False, sheet="Portugal", tab="Liga - Atual", pos="", nation=""):
    return dict(name=name, club=club, youth=youth, sheet=sheet, tab=tab, pos=pos, nation=nation)


def decide(legends, rows=(), sheets=()):
    return M.decide(legends, list(rows), list(sheets), CLUBS_M, family, lambda x: None, None,
                    lambda code: F.sheet_slots(code)[0])


def row(n, name, team, ca=150, pa=155, pos="ST", country="Portugal"):
    return (n, name, team, "Portugal", str(ca), str(pa), pos, country)


def test_comparativo_row_by_name_club_and_ability():
    v = decide({"u": legend("Mario Silva", 1478)}, [row(10, "Mario Silva", "FC Porto")])
    assert v["u"]["how"] == "row" and v["u"]["row"] == 10


def test_comparativo_row_needs_ca_within_ten():
    v = decide({"u": legend("Mario Silva", 1478, ca=150)}, [row(10, "Mario Silva", "FC Porto", ca=139)])
    assert v["u"]["how"] != "row"


def test_comparativo_row_needs_his_club():
    v = decide({"u": legend("Mario Silva", 1478)}, [row(10, "Mario Silva", "Rio Ave")])
    assert v["u"]["how"] != "row"


def test_one_row_one_legend():
    v = decide({"a": legend("Mario Silva", 1478, ca=150), "b": legend("Mario Silva", 1478, ca=146)},
               [row(10, "Mario Silva", "FC Porto", ca=149)])
    assert [v[u].get("row") for u in "ab"].count(10) == 1 and v["a"].get("row") == 10


def test_found_in_a_senior_squad_sheet():
    v = decide({"u": legend("Mario Silva", 1478)}, sheets=[sheet("Mario Silva", "FC Porto")])
    assert v["u"]["how"] == "sheet"


def test_youth_tab_only_counts_for_the_young():
    young = legend("Mario Silva", 1478, dob=(1, 1, 2008))
    old = legend("Mario Silva", 1478, dob=(1, 1, 1990))
    s = [sheet("Mario Silva", "FC Porto", youth=True, tab="Camadas Jovens")]
    assert decide({"u": young}, sheets=s)["u"]["how"] == "youth"
    v = decide({"u": old}, sheets=s)["u"]          # Morata, Thiago: kept, career fixed
    assert v["how"] == "sheet" and v.get("youth_tab")


def test_nowhere_is_removed():
    assert decide({"u": legend("Mario Silva", 1478)})["u"]["how"] == "removed"


def test_fm26_record_is_never_removed():
    assert decide({"u": legend("Mario Silva", 1478, protected=True)})["u"]["how"] == "protected"


def test_fm24_record_is_asked_about():
    assert decide({"u": legend("Mario Silva", 1478, fm24=True)})["u"]["how"] == "ask"


def test_full_name_at_another_club_is_held():
    v = decide({"u": legend("Mario Silva", 1478)}, sheets=[sheet("Mario Silva", "Rio Ave")])
    assert v["u"]["how"] == "hold" and v["u"]["other"]


def test_selecoes_sheet_never_holds_him():
    v = decide({"u": legend("Mario Silva", 1478)}, sheets=[sheet("Mario Silva", "Rio Ave", sheet="Seleções")])
    assert v["u"]["how"] == "removed"


def test_surname_on_his_clubs_sheet_is_held():
    """Robert Charlton = Bobby Charlton: the file holds the legal name."""
    v = decide({"u": legend("Robert Charlton", 1478)}, sheets=[sheet("Bobby Charlton", "FC Porto")])
    assert v["u"]["how"] == "hold"


def test_near_spelling_at_his_club_is_found():
    v = decide({"u": legend("Johan Cruijff", 992)}, sheets=[sheet("Johan Cruyff", "AFC Ajax")])
    assert v["u"]["how"] == "sheet" and v["u"]["near"] == "Johan Cruyff"


def test_near_spelling_at_another_club_is_not_him():
    v = decide({"u": legend("Johan Cruijff", 992)}, sheets=[sheet("Johan Cruyff", "FC Porto")])
    assert v["u"]["how"] == "removed"


def test_portuguese_club_name_on_the_sheet():
    """19 Copenhagen legends were dropped as 'at another club' (2026-12-11)."""
    v = decide({"u": legend("Jesper Grønkjær", 505)},
               sheets=[sheet("Jesper Grønkjær", "FC Copenhaga", sheet="Dinamarca")])
    assert v["u"]["how"] == "sheet"


def test_goalkeeper_is_not_an_outfield_namesake():
    """A short name and a clashing position (GK vs outfield) is not him."""
    L = legend("Domingos Paciência", 1478, slots={"ST"})
    v = decide({"u": L}, sheets=[sheet("Domingos", "FC Porto", pos="GR")])
    assert v["u"]["how"] != "sheet"


def test_same_kind_nationality_and_position():
    """Portugal's Aldair is not Roma's Brazilian centre-back."""
    L = legend("Aldair", 1, nation_terms={"portugal", "por"}, groups={"att"})
    assert not M.same_kind(L, "BRA", "DC")
    assert M.same_kind(L, "POR", "PL")
    assert M.same_kind(L, "", "")            # unknown never blocks


def test_player_attributes_beat_a_stray_n_change():
    """The converter's staff test fires on any N change; NEUI or Npaf on a record
    with a player's attributes and no staff ability is still a player (user,
    2026-12-12: Alexis Sanchez, Dzeko, Vidal, Douglas Costa, Bravo, Ingesson,
    Simplicio). A real coach with staff attributes stays staff."""
    from xmlkit import Changes
    ch = Changes()
    for p in F.ATTRIBUTES[:25]:
        ch.set_int(1, p, 12)
        ch.set_int(2, p, 12)
        ch.set_int(3, p, 12)
    ch.set_int(1, "NEUI", 1)
    ch.set_int(2, "NEUI", 1)
    ch.set_int(2, "NDmo", 15)             # a coach who also has player attributes
    for p in F.ATTRIBUTES[:5]:
        ch.set_int(4, p, 12)              # too few attributes to call him a player
    ch.set_int(4, "Npaf", 2)
    staff = {"1", "2", "4"}
    assert F.players_typed_as_staff(ch.recs, staff) == {"1"}


# ---------------------------------------------------------------- date of birth

def _ff_record(name, doy, year, nation, lead=b"\x01\x02\x03"):
    import struct
    return (lead + b"\xff\xff\xff\xff\x00" + struct.pack("<I", len(name)) + name
            + struct.pack("<HH", doy, year) + b"\x00" * 14 + struct.pack("<I", nation) + b"\x00" * 8)


@pytest.mark.parametrize("name", [b"", b"Jordan Lewis Jones"])
def test_dob_pos_ff(name):
    # FM27 records whose full-name string follows ff ff ff ff 00, often empty
    # (Glen Kamara, Jordan Jones; 2026-12-12): the date right after it
    rec = _ff_record(name, 301, 1995, 768)
    at = F.dob_pos_ff(rec)
    assert at == 3 + 9 + len(name)
    assert F.dob_pos_any(rec)[0] == at


def test_dob_pos_ff_needs_a_nation():
    # no plausible nation id 18 bytes on: not a birth block
    assert F.dob_pos_ff(_ff_record(b"", 301, 1995, 0)) == -1


@pytest.mark.parametrize("born,young", [((2, 7, 2005), True), ((1, 7, 2005), False), ((30, 6, 2005), False),
                                        ((22, 5, 2011), True), ((1, 1, 2005), False), (None, False)])
def test_under_21_is_the_season_start(born, young):
    """Only a player under 21 on 1 July 2026 gets a negative PA (user, 2026-12-21: the
    rule had taken everyone born in 2005, legends of 21 included)."""
    assert F.under_21(born) is young
