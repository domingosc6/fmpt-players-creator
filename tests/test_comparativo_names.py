"""Names written to the Comparativo (user, 2026-12-17)."""
import xml.etree.ElementTree as ET

import fm27_fix as A


def name(prop, value):
    return ET.fromstring('<record><unsigned id="property" value="%d"/><string id="new_value" value="%s"/></record>'
                         % (int.from_bytes(prop.encode(), "big"), value))


def test_ronaldinho_is_not_ronaldo_de_assis_moreira():
    rs = [name("Pfna", "Ronaldo"), name("Psna", "Moreira"), name("Pfln", "Ronaldo de Assis Moreira")]
    assert A.shown_name(rs, "x") == "Ronaldo Moreira"
    assert A.shown_name(rs + [name("Pcna", "Ronaldinho Gaúcho")], "x") == "Ronaldinho Gaúcho"
    assert A.shown_name([], "Ronaldo") == "Ronaldo"


def test_half_a_name_is_completed_from_the_database():
    """Steve Bould's file changes his first name alone; the row read "Stephen"."""
    db = {"Pfna": "Steve", "Psna": "Bould"}
    assert A.shown_name([name("Pfna", "Stephen"), name("Pfln", "Stephen Andrew Bould")], "x", db) == "Stephen Bould"
    assert A.shown_name([name("Psna", "Valdez")], "x", {"Psna": "Haedo", "Pcna": "Nelson Valdez"}) == "Nelson Valdez"


def test_short_club_name_is_never_a_bare_prefix():
    """Other Nations came out with "Anorth" and "Prish" for Anorthosis and Prishtina (2026-12-18)."""
    assert A.short_club_name({"n": "Anorthosis Famagusta", "t": ["Anorth", "Anorthosis"]}) == "Anorthosis"
    assert A.short_club_name({"n": "Vitoria Futebol Clube", "t": ["Vit. Setubal"]}) == "Vitoria Futebol Clube"
    assert A.short_club_name({"n": "Vitoria Setubal Futebol Clube", "t": ["Vit. Setubal", "Vit"]}) == "Vit. Setubal"
    assert A.short_club_name({"n": "Clube de Futebol Estrela da Amadora", "t": ["Estrela Amadora", "Estr"]}) == "Estrela Amadora"
    assert A.short_club_name({"n": "FC Prishtina", "t": ["Prish"]}) == "FC Prishtina"

def test_extinct_clubs_get_no_league_from_the_empty_nation_row():
    """Skonto, Khimki and Pasching read "Portugal" (2026-12-18)."""
    na = {1: "Portugal", 2: "Portugal", 3: "Spain", 4: None, 5: "Albania", 6: None}
    got = A.vote_nations({1: A.NO_NATION, 2: A.NO_NATION, 3: A.NO_NATION, 4: A.NO_NATION, 5: 126, 6: 126}, na.get)
    assert got[4] == "" and got[1] == "" and got[6] == "Albania"

def test_short_club_name_keeps_the_clubs_own_word():
    """Leicester City is not "City", Huddersfield Town not "Town" (2026-12-18)."""
    assert A.short_club_name({"n": "Leicester City", "t": ["City", "Leicester"]}) == "Leicester"
    assert A.short_club_name({"n": "Huddersfield Town", "t": ["Town"]}) == "Huddersfield Town"
    assert A.short_club_name({"n": "Liga Deportiva Alajuelense", "t": ["Liga", "Alajuelense"]}) == "Alajuelense"


def test_teams_tab_gives_name_and_country(tmp_path):
    """The Comparativo's own Teams tab names the club (Juventus, not "Juve"); an id two names claim names none."""
    p = tmp_path / "ids.json"
    p.write_text('{"Juventus|Italy": "1139", "America-RJ|Brazil": "5", "America-RN|Brazil": "5"}', encoding="utf-8")
    got = A.teams_tab_clubs(str(p))
    assert got == {1139: ("Juventus", "Italy")}


def test_extinct_club_nation_from_the_competitions_on_its_rows():
    """Skonto's seasons name the Latvian league; a tie names nobody (2026-12-18)."""
    comp = {10: "Latvia", 11: "Latvia", 20: "Italy", 21: "United States"}.get
    got = A.competition_nations([(1204, 10), (1204, 11), (1204, None), (7, 20), (7, 21)], comp)
    assert got == {1204: "Latvia"}

def test_short_club_name_needs_only_one_word_of_its_own():
    """Blooming, not "Club Social, Cultural y Deportivo Blooming"; Dinamo Tirana, not its legal name (2026-12-18)."""
    assert A.short_club_name({"n": "Club Social, Cultural y Deportivo Blooming", "t": ["Blooming"]}) == "Blooming"
    assert A.short_club_name({"n": "Futboll Klub Dinamo Tirana", "t": ["Dinamo Tirana", "Dinamo"]}) == "Dinamo Tirana"
    assert A.short_club_name({"n": "Real Hervido", "t": ["Real"]}) == "Real Hervido"
