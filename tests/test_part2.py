"""Part 2 (scripts/fm27_part2.py, CLAUDE.md 5i): which youth-tab block a player joins."""
import fm27_part2 as P

PARTIZAN, OFK, ESPANYOL, BARCA, MILAN, ATL_MILAN, ALAVES, STUB = 1, 2, 3, 4, 5, 6, 9, 10
NAMES = {PARTIZAN: ["FK Partizan Beograd", "Partizan"], OFK: ["OFK Beograd"],
         ESPANYOL: ["RCD Espanyol de Barcelona", "Espanyol"], BARCA: ["Barcelona"],
         MILAN: ["Associazione Calcio Milan", "A.C. Milan"], ATL_MILAN: ["Atletico Milan"],
         ALAVES: ["Deportivo Alaves", "Alaves"], STUB: ["Deportivo Alaves"]}
# the name index resolves loosely: "AC Milan" comes back as Atletico Milan
RESOLVE = {"OFK Beograd": OFK, "Barcelona": BARCA, "AC Milan": ATL_MILAN, "Partizan Beograd": PARTIZAN,
           "Deportivo Alaves": STUB}


class _Names:
    def fetch(self, keys):
        pass

    def entry(self, kind, cid):
        n = NAMES[cid]
        return {"n": n[0], "t": n[1:], "na": "" if cid == STUB else "X"}


class _Clubs:
    def same(self, t, na, c, fam):           # every word of the text in the club's name
        words = {w for n in NAMES[c] for w in n.lower().replace(".", "").split()}
        return {w for w in t.lower().split() if len(w) > 3} <= words

    def resolve(self, t, na):
        return RESOLVE.get(t)

    def pool(self, c):
        import fm27_membership as M
        return {w for n in NAMES[c] for w in M.club_words(n)}


def _planner():
    p = P.Planner.__new__(P.Planner)
    p.clubs, p.namer, p.fam = _Clubs(), _Names(), (lambda a, b: False)
    return p


def test_another_clubs_own_name_never_counts():
    # the word test alone put Partizan's youth player in OFK Beograd's block (2026-12-12)
    p = _planner()
    assert p.spelling([("OFK Beograd", None)], PARTIZAN) == ""
    assert p.spelling([("Barcelona", None)], ESPANYOL) == ""


def test_the_clubs_own_name_wins():
    p = _planner()
    assert p.spelling([("OFK Beograd", None), ("Partizan", None)], PARTIZAN) == "Partizan"
    assert p.spelling([("Barcelona", None), ("Espanyol", None)], ESPANYOL) == "Espanyol"


def test_a_loose_index_hit_does_not_block_the_word_test():
    p = _planner()
    assert p.spelling([("AC Milan", None)], MILAN) == "AC Milan"
    assert p.spelling([("Partizan Beograd", None)], PARTIZAN) == "Partizan Beograd"


FERRO_CE, FERRO_SP = 7, 8
NAMES.update({FERRO_CE: ["Ferroviário Atlético Clube SAF (CE)"], FERRO_SP: ["Associação Ferroviária de Esportes"]})
RESOLVE["Ferroviária-SP"] = FERRO_SP


class _NearClubs(_Clubs):
    def same(self, t, na, c, fam):           # Ferroviária reads near Ferroviário
        return t == "Ferroviária-SP" and c == FERRO_CE or super().same(t, na, c, fam)


def test_a_near_spelling_of_another_club_never_counts():
    # Pablo's Ferroviario (Ceara) went to Ferroviaria-SP's block (2026-12-12)
    p = _planner()
    p.clubs = _NearClubs()
    assert p.spelling([("Ferroviária-SP", None)], FERRO_CE) == ""


def test_a_stub_with_no_nation_is_no_rival_club():
    # the index reads "Deportivo Alaves" as a nationless stub, not Alaves (2026-12-12)
    assert _planner().spelling([("Deportivo Alaves", None)], ALAVES) == "Deportivo Alaves"


def test_a_club_from_another_country_of_an_avulsos_sheet_never_counts():
    # Avulsos - America do Sul mixes countries: "Colo-Colo" (Chile) is nothing in
    # Uruguay, and matched Rentistas ("Bichos Colorados") on the abbreviation rule.
    # Looked up anywhere it is Colo-Colo itself (2026-12-12).
    RENTISTAS, COLO = 11, 12
    names = {RENTISTAS: ["Club Atletico Rentistas", "Bichos Colorados"], COLO: ["Colo Colo", "Colo-Colo"]}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return {"n": names[cid][0], "t": names[cid][1:], "na": "X"}

    class Clubs:
        def resolve(self, t, na):
            return COLO if (t == "Colo-Colo" and na is None) else None

        def pool(self, c):
            import fm27_membership as M
            return {w for n in names[c] for w in M.club_words(n)}

    clubs = Clubs()
    assert P.names_another_club("Colo-Colo", clubs.resolve("Colo-Colo", "Uruguay"), RENTISTAS,
                                clubs, lambda a, b: False, Names())


def test_a_defunct_club_named_exactly_beats_a_near_spelling():
    # FK Kauno Zalgiris' youth player went to FBK Kaunas' block: FBK Kaunas has no
    # nation in the index (defunct), which read as a stub, and every word of it is
    # in Kauno Zalgiris' index names (2026-12-13)
    KAUNO, FBK = 13, 14
    names = {KAUNO: ["FK Kauno Zalgiris", "Kauno Zalgiris", "Zalgiris Kaunas"], FBK: ["FBK Kaunas", "FBK", "Geltonai Zali"]}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return {"n": names[cid][0], "t": names[cid][1:], "na": "" if cid == FBK else "X"}

    class Clubs:
        def resolve(self, t, na):
            return FBK if t == "FBK Kaunas" else None

        def pool(self, c):
            import fm27_membership as M
            return {w for n in names[c] for w in M.club_words(n)}

    clubs = Clubs()
    assert P.names_another_club("FBK Kaunas", FBK, KAUNO, clubs, lambda a, b: False, Names())


def test_an_avulsos_row_under_another_countrys_tab_never_counts():
    # FK Olimpik Sarajevo's youth player went to Honduras' C.D. Olimpia (2026-12-13)
    p = P.Planner.__new__(P.Planner)
    p.struct, p.nation_sheet = {}, {}
    p.sheet = [{"club": "C.D. Olimpia", "sheet": "Avulsos - Europa", "tab": "Honduras"}]
    p.team_nation = lambda c: "Bosnia and Herzegovina"
    p.sheets = type("S", (), {"youth_tab": staticmethod(lambda tab: False)})()
    seen = []
    p.spelling = lambda texts, c: seen.extend(texts) or ""
    p.placement(1)
    assert seen == []


def test_a_jong_side_follows_its_parent_club():
    # Jong Ajax has no youth tab of its own: Mokio and Abdalla belong in Ajax's block (2026-12-14)
    JONG, AJAX = 856118, 856
    names = {JONG: {"n": "Jong Ajax", "t": ["JONGAJAX", "Jong Ajax"], "na": ""},
             AJAX: {"n": "AFC Ajax", "t": ["Ajax"], "na": "Netherlands"}}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return names.get(cid)

    class Build:
        def resolve_club(self, t, na, cache):
            return {"id": AJAX} if t == "Ajax" else None

    class F:
        as_dbid = staticmethod(lambda x: x)

    p = P.Planner.__new__(P.Planner)
    p.namer, p.build, p.cache, p.F = Names(), Build(), None, F
    assert p.parent_club(JONG) == AJAX
    assert p.parent_club(AJAX) == AJAX
