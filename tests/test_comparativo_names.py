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
