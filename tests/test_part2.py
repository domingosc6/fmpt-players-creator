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




def test_a_club_name_written_without_its_spaces_is_still_that_club():
    # "CA Talleres" in the Argentina sheet is Talleres de Cordoba, whose index names
    # include "catalleres": not Talleres de Remedios de Escalada's block (2026-12-14)
    REMEDIOS, CORDOBA = 15, 16
    names = {REMEDIOS: ["Club Atletico Talleres de Remedios de Escalada", "Talleres (RE)"],
             CORDOBA: ["Club Atletico Talleres de Cordoba", "CATALLERES", "Talleres"]}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return {"n": names[cid][0], "t": names[cid][1:], "na": "Argentina"}

    class Clubs:
        def pool(self, c):
            import fm27_membership as M
            return {w for n in names[c] for w in M.club_words(n)}

    assert P.names_another_club("CA Talleres", CORDOBA, REMEDIOS, Clubs(), lambda a, b: False, Names())


def test_a_near_club_spelling_keeps_its_first_letter():
    # Nimba FC (Liberia) matched Simba FC and Enyimba FC on the near-spelling rule (2026-12-14)
    import fm27_membership as M
    assert not M.near_word("nimba", "simba")
    assert not M.near_word("nimba", "enyimba")
    assert M.near_word("krylja", "krylya")


def test_a_dash_two_side_follows_its_parent_club():
    # Sheriff Tiraspol-2 and Ararat-Armenia-2 Yerevan are reserve sides: their youth
    # players belong in the parent's block (2026-12-14)
    B2, SHERIFF = 59007630, 478105
    names = {B2: {"n": "FC Sheriff Tiraspol-2", "t": [], "na": ""},
             SHERIFF: {"n": "FC Sheriff Tiraspol", "t": [], "na": "Moldova"}}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return names.get(cid)

    class Build:
        def resolve_club(self, t, na, cache):
            return {"id": SHERIFF} if t == "FC Sheriff Tiraspol" else None

    class F:
        as_dbid = staticmethod(lambda x: x)

    p = P.Planner.__new__(P.Planner)
    p.namer, p.build, p.cache, p.F = Names(), Build(), None, F
    assert p.parent_club(B2) == SHERIFF


def test_a_reserve_side_never_follows_a_club_that_does_not_answer_to_its_name():
    # Dinamo-BGUFK Minsk's short name "Din-2" stripped to "Din", which the index
    # resolved to CSM Resita; its other name "Dinamo-2 Minsk" is Dinamo Minsk (2026-12-14)
    B2, DINAMO, RESITA = 7481171, 303, 57131211
    names = {B2: {"n": "FC Dinamo-BGUFK Minsk", "t": ["Din-2", "Dinamo-2 Minsk"], "na": ""},
             DINAMO: {"n": "FC Dinamo Minsk", "t": ["Dinamo Minsk"], "na": "Belarus"},
             RESITA: {"n": "CSM Resita", "t": ["Milanul din Banat"], "na": "Romania"}}

    class Names:
        def fetch(self, keys):
            pass

        def entry(self, kind, cid):
            return names.get(cid)

    class Build:
        def resolve_club(self, t, na, cache):
            return {"id": {"Din": RESITA, "Dinamo Minsk": DINAMO}[t]} if t in ("Din", "Dinamo Minsk") else None

    class F:
        as_dbid = staticmethod(lambda x: x)

    p = P.Planner.__new__(P.Planner)
    p.namer, p.build, p.cache, p.F = Names(), Build(), None, F
    assert p.parent_club(B2) == DINAMO


def test_a_sheet_club_marked_not_that_club_never_counts():
    # "FC Yerevan" took BKMA Yerevan's youth player on the city word alone (2026-12-14)
    import fm27_membership as M
    assert (M.fold("FC Yerevan"), 59036309) in M.SHEET_CLUB_NOT
    assert (M.fold("Ararat Yerevan"), 59136074) in M.SHEET_CLUB_NOT


def test_a_youth_block_takes_the_youth_tabs_own_spelling_first():
    # "Koln" (senior tab, exact) opened a second block beside the youth tab's
    # "FC Koln" (2026-12-14)
    import inspect
    src = inspect.getsource(P.Planner.placement)
    assert "youth_tab" in src and "self.spelling(cand(youth), cid, True) or" in src


def test_a_futures_side_is_a_reserve_side():
    # RSC Anderlecht Futures follows RSC Anderlecht (2026-12-14)
    assert P.SUFFIX.search("RSC Anderlecht Futures")
    assert P.SUFFIX.sub("", "RSC Anderlecht Futures") == "RSC Anderlecht"


def test_spelling_prefers_an_exact_name_before_a_loose_youth_tab_one():
    # "AC Milan" (youth tab, loose) took Inter's player while the youth tab's own
    # "Internazionale" sat there too (2026-12-14)
    import inspect
    src = inspect.getsource(P.Planner.spelling)
    assert "exact_only" in src and "short(x) <= set(n.split())" in src


def test_not_that_club_beats_the_exact_name_test():
    # Fluminense (PI) answers to "fluminense ec" in the index, so the sheet's
    # "Fluminense" (Rio) passed as its exact name (David Ricardo, 2026-12-15)
    import fm27_membership as M

    class Namer:
        def fetch(self, xs):
            pass

        def entry(self, kind, c):
            return {"n": "Fluminense Esporte Clube (PI)", "t": ["fluminense ec"], "na": "Brazil"}

    class Clubs:
        def same(self, *a):
            return True

        def resolve(self, *a):
            return 323
    pl = P.Planner.__new__(P.Planner)
    pl.namer, pl.clubs, pl.fam = Namer(), Clubs(), lambda a, b: False
    assert (M.fold("Fluminense"), M.as_id(319158)) in M.SHEET_CLUB_NOT
    assert pl.spelling([("Fluminense", "Brazil")], 319158, True) == ""
    assert (M.fold("FC Moskva"), M.as_id(477560)) in M.SHEET_CLUB_NOT


def test_missed_players_command_exists():
    """Players out on loan are judged at the club holding their contract (user,
    2026-12-21: Lamine Ballo, Inter, filed under AlbinoLeffe by the name index)."""
    import fm27_part2 as P2
    import fm27_fix as F
    assert callable(P2.cmd_missed) and callable(F.Edition.contract_club)


def test_loaned_in_is_not_judged(tmp_path, monkeypatch):
    """A player skipped as loaned in still belongs to his contracting club's plan (user's
    Vicenza list: Meneguzzo, skipped at Atalanta, contract at Vicenza)."""
    import json
    import fm27_part2 as P2
    od = tmp_path / "work" / "part2" / "Italy"
    od.mkdir(parents=True)
    (od / "dry.json").write_text(json.dumps([
        {"dbid": 1, "case": "loaned in - his contracting club's responsibility"},
        {"dbid": 2, "case": "not a member - retire (youth threshold)"}]), encoding="utf-8")
    monkeypatch.setattr(P2, "ROOT", str(tmp_path))
    assert P2.judged_dbids() == {2}


def test_loan_clear_is_the_authors_shape():
    """A loaned-out player's retirement clears the loan as the author's own do (user,
    2026-12-22): PLcl, a record of code 1853322860 with Ttea -1."""
    import random
    import fm27_part2 as P2
    r = P2.loan_clear(5, random.Random(1))
    nv = r.find('record[@id="new_value"]')
    assert r.find("unsigned[@id='property']").get("value") == "1347183468"
    assert nv.find("unsigned[@id='id']").get("value") == "1853322860"
    assert nv.find("large[@id='Ttea']").get("value") == "-1"
    assert r.find("integer[@id='db_random_id']") is not None
