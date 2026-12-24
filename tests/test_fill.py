"""scripts/fm27_fill.py: the "fill" decisions (user, 2026-12-17: Sepp Maier had no main
position, Hargreaves no nationality, Tomasz Zdebel half a name)."""
import random
import xml.etree.ElementTree as ET

import pytest

import build
import fm27_fill as A

c = A.F.c


def change(uid, prop, value):
    return build.int_op(uid, prop, value, random.Random(1))


def test_the_position_replaces_the_rating_and_follows_his_last_change():
    rs = [change("7", "Pgoa", 2), change("7", "PCAB", 181), change("8", "Pgoa", 1)]
    out = A.fill(rs, {"7": {"position": "Pgoa"}})
    assert [(A.uid_of(r), c.rec_prop(r), r.find('*[@id="new_value"]').get("value")) for r in out] == [
        ("7", "PCAB", "181"), ("7", "Pgoa", "20"), ("8", "Pgoa", "1")]
    again = A.fill(out, {"7": {"position": "Pgoa"}})
    assert [ET.tostring(r) for r in again] == [ET.tostring(r) for r in out]


def test_a_nation_carries_both_of_its_ids():
    op = A.fill_ops("7", {"nation": 771}, random.Random(1))["Pnti"]
    nv = op.find('record[@id="new_value"]')
    assert nv.find('integer[@id="DBID"]').get("value") == "771"
    assert nv.find('large[@id="Nnat"]').get("value") == str(771 * 4294967297)


def test_a_legend_who_is_not_in_the_file_stops_the_run():
    with pytest.raises(ValueError):
        A.fill([change("8", "PCAB", 1)], {"7": {"position": "Pgoa"}})


def test_a_recreated_legend_gets_the_names_the_file_leaves_to_fm():
    """The file changed only the full name (Terry Butcher) or one half (Milan Baros), and
    FM27 has no record behind it: the editor showed no name at all (user, 2026-12-24)."""
    lost = A.F.lost_names
    butcher = {"Pfna": "Terry", "Psna": "Butcher"}
    assert lost({"Pfln", "PCAB"}, [{}, butcher]) == butcher
    assert lost({"Psna"}, [{"Pfna": "Milan", "Psna": "Baros"}]) == {"Pfna": "Milan"}
    assert lost({"Pfln"}, [{}, {}], {"name": "Bobby Charlton"}) == {"Pfna": "Bobby", "Psna": "Charlton"}
    assert lost({"Pfna", "Psna"}, [butcher]) == {}
    assert lost({"Pcna"}, [butcher]) == butcher      # Bruno Alves: a common name typed, then cleared
    assert lost({"Pfln"}, [{}], None) == {}


def test_a_club_goes_ahead_of_the_contract_dates():
    """Setting a club wipes the contract dates after it in time (Jean-Claude Osman)."""
    rs = [change("7", "PCAB", 127), build.date_op("7", "Pcjd", (1, 7, 2018), random.Random(1)),
          build.date_op("7", "Pcex", (30, 6, 2028), random.Random(1))]
    want = {"7": {"club": 846, "position": "Pdrs"}}
    out = A.fill(rs, want)
    assert [c.rec_prop(r) for r in out] == ["PCAB", "Pcti", "Pcjd", "Pcex", "Pdrs"]
    assert [c.rec_prop(r) for r in A.fill(out, want)] == ["PCAB", "Pcti", "Pcjd", "Pcex", "Pdrs"]
