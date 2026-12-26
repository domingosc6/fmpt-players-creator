"""The full sheet (user, 2026-12-25): every field of the profile from one workbook, preferred
moves as Yes/No columns, relations in their own tab. The simple sheet stays as it was."""
import random
import xml.etree.ElementTree as ET

import pytest

import build
import create_legends as cl
import full_sheet as F

SIMPLE = {"Position": "PL", "Name": "Fernando Gomes", "Nation": "POR", "Team": "1478", "Season": "1983",
          "Website": "https://example.org/a", "Exists": "N", "AlternateWebsite": "https://example.org/b",
          "CA": "165", "PA": "167", "CR": "", "HR": "", "WR": "", "DOB": ""}


def value(op):
    el = op.find("*[@id='new_value']")
    return el.tag, el.get("value")


def applied(raw, ops=(), created=True):
    flags = []
    new, lines = F.apply(list(ops), 7, F.parse(raw), random.Random(1), flags, created=created)
    return [(F.prop(o),) + value(o) for o in new], flags, lines


def test_the_simple_sheet_is_read_as_before():
    row = cl.sheet_row(SIMPLE, 2026)
    assert row["full"] is None
    assert row["urls"] == ["https://example.org/a", "https://example.org/b"]
    ops, flags = [object()], []
    assert F.apply(ops, 7, None, None, flags) == (ops, []) and not flags


def test_curls_ball_is_a_move_not_a_website():
    """'url' sits inside "Curls Ball": the creator took its "No" for a source."""
    row = cl.sheet_row(dict(SIMPLE, **{"Curls Ball": "No", "Finishing": "18"}), 2026)
    assert row["urls"] == ["https://example.org/a", "https://example.org/b"]
    assert row["full"]["moves"] == {"PMcb": False} and row["full"]["attributes"] == {"PDfn": 18}
    for header in ("Website", "alternate_website", "Link 2", "URL", "Player_URL"):
        assert cl.sheet_row({"Name": "x", header: "https://example.org/c"}, 2026)["urls"] == ["https://example.org/c"]


def test_no_two_columns_write_the_same_field():
    codes = [c for t in (F.NAMES, F.POSITIONS, F.ATTRIBUTES, F.MOVES) for c in t.values()]
    codes += [spec[0] for spec in F.FIGURES.values()]
    assert len(codes) == len(set(codes)) and all(len(c) == 4 for c in codes)
    assert (len(F.POSITIONS), len(F.ATTRIBUTES), len(F.MOVES)) == (14, 54, 61)
    assert set(F.POSITIONS.values()) == set(__import__("fm27_fix").POSITIONS)
    assert set(F.ATTRIBUTES.values()) == set(__import__("fm27_fix").ATTRIBUTES)


def test_empty_cells_write_nothing():
    got, flags, _ = applied({"Name": "x", "Finishing": "18", "Heading": "", "Places Shots": "", "Height": ""})
    assert got == [("PDfn", "string", "18")] and not flags


def test_positions_go_highest_first():
    """The editor makes a new player a 20 at centre back when a lower rating comes first."""
    got, flags, _ = applied({"ML": "14", "AML": "20", "ST": "18", "DC": "0"})
    assert got == [("Paml", "integer", "20"), ("Pace", "integer", "18"), ("Pmls", "integer", "14")] and not flags
    assert "No position is rated 20" in applied({"ML": "14"})[1][0]


def test_the_sheet_replaces_what_the_sources_gave():
    rng = random.Random(2)
    ops = [build.int_op(7, "Pdce", 20, rng), build.int_op(7, "Phes", 170, rng), build.int_op(7, "Piap", 5, rng)]
    got, _, _ = applied({"ST": "20", "Height": "176"}, ops)
    assert got == [("Piap", "integer", "5"), ("Phes", "integer", "176"), ("Pace", "integer", "20")]


def test_moves_of_a_player_fm_already_has_can_be_switched_off():
    raw = {"Places Shots": "Yes", "Dives Into Tackles": "No", "Curls Ball": ""}
    assert applied(raw)[0] == [("PMps", "boolean", "true")]
    assert applied(raw, created=False)[0] == [("PMps", "boolean", "true"), ("PMdt", "boolean", "false")]


def test_what_the_editor_would_refuse_is_reported_not_written():
    got, flags, _ = applied({"Finishing": "21", "Heading": "abc", "Hair Colour": "Green", "Places Shots": "maybe",
                             "Finnishing": "18", "Skin Tone": "Skin Tone 4"})
    assert got == [("Pskt", "integer", "3")]
    assert len(flags) == 5 and any("'finnishing'" in f for f in flags)


def grid(ops, code):
    """Replay a relations grid as the editor does: a change lands on the first row its snapshot fits."""
    rows = []
    for op in ops:
        if F.prop(op) != code:
            continue
        nv = op.find("record[@id='new_value']")
        if nv.find("integer[@id='lsop']").get("value") == "0":
            rows.append({"leve": "100", "ref": None, "rrea": "1"})
            continue
        o = nv.find("record[@id='olvl']")
        ref = next((x.get("value") for x in o.iter("large")), None)
        want = {"leve": o.find("integer[@id='leve']").get("value"), "ref": ref}
        reason = o.find("integer[@id='rrea']")
        if reason is not None:
            want["rrea"] = reason.get("value")
        row = next(r for r in rows if all(r[k] == v for k, v in want.items()))      # StopIteration = dropped
        v = nv.find("*[@id='value']")
        col = {F.LEVEL_COL: "leve", F.REASON_COL: "rrea"}.get(nv.find("unsigned[@id='id']").get("value"), "ref")
        row[col] = v.find("large").get("value") if col == "ref" else v.get("value")
    return rows


def test_relations_land_on_their_own_rows():
    rel = [("Favourite club", "Porto", "1478", "100", "Supporter"), ("Favourite club", "Gijon", "1744", "50", "Player"),
           ("Disliked club", "Benfica", "1487", "80", ""), ("Favourite person", "P", "976196259647110603", "90", "Manager"),
           ("Disliked person", "Q", "4200624", "100", "")]
    rows = [dict(zip(("Kind", "Who", "FM id", "Level", "Reason"), r)) for r in rel]
    flags = []
    ops, written = F._relations(7, rows, None, random.Random(1), flags)
    s = F.UNIQUE
    assert not flags and len(written) == 5
    assert grid(ops, "Pfvc") == [{"leve": "100", "ref": str(1478 * s), "rrea": "1"},
                                 {"leve": "50", "ref": str(1744 * s), "rrea": "2"}]
    assert grid(ops, "Pdsc")[0]["leve"] == "80"
    assert grid(ops, "Pfvp") == [{"leve": "90", "ref": "976196259647110603", "rrea": "6"}]
    assert grid(ops, "Pdsp")[0]["ref"] == str(4200624 * s)


def test_a_person_without_a_reason_is_not_written_as_a_parent():
    flags = []
    ops, _ = F._relations(7, [{"Kind": "Favourite person", "Who": "P", "FM id": "12", "Level": "", "Reason": ""}],
                          None, random.Random(1), flags)
    assert ops == [] and "reason" in flags[0]


def test_the_workbook(tmp_path):
    openpyxl = pytest.importorskip("openpyxl")
    import datetime
    wb = openpyxl.Workbook()
    ws, rel = wb.active, wb.create_sheet("Relations")
    ws.title = "Players"
    ws.append(["Name", "Team", "Season", "DOB", "RCA", "Finishing", "Places Shots"])
    ws.append(["Gomes", 1478, 1983.0, datetime.datetime(1956, 11, 22), 164, 18, "Yes"])
    ws.append([None, None, None, None, "", None, None])                    # a formula row with no player
    rel.append(["Player", "Kind", "Who", "FM id", "Level", "Reason"])
    rel.append(["Gomes", "Favourite club", "Porto", 1478, 100, "Supporter"])
    rel.append(["Gomez", "Favourite club", "Porto", 1478, 100, "Supporter"])
    wb.save(tmp_path / "s.xlsx")
    raw, relations = F.read_workbook(str(tmp_path / "s.xlsx"))
    lost = F.attach_relations(raw, relations)
    row, = [cl.sheet_row(r, 2026) for r in raw]
    assert (row["target_club"], row["prime_season"], row["dob"]) == ("1478", "1983", (22, 11, 1956))
    assert row["full"]["attributes"] == {"PDfn": 18} and len(row["full"]["relations"]) == 1
    assert not row["full"]["problems"] and len(lost) == 1 and "Gomez" in lost[0]


def test_the_notes_on_a_row_are_not_unknown_columns():
    """Country Tab, Created and Profile From say where a row copied from the first sheet came from."""
    notes = {"Country Tab": "Chile", "Created": "No", "Profile From": "FM27", "XML File": "Brazil"}
    assert F.parse(dict(SIMPLE, **notes)) is None
    assert cl.sheet_row(dict(SIMPLE, **notes), 2026)["xml_file"] == "Brazil"
    assert F.parse(dict(notes, Finishing="18"))["problems"] == []


def test_one_xml_per_country(tmp_path):
    """The XML File column decides, not the tab he came from; nobody ends up in two files."""
    import xml.etree.ElementTree as ET
    done = []
    for i, (name, country) in enumerate([("Pulgar", "Brazil"), ("Gomes", "Portugal"), ("Neto", "brazil "),
                                         ("Hwang", ""), ("Typo", "Spian")]):
        p = str(tmp_path / (name + ".xml"))
        build.write_changeset(p, [build.int_op(100 + i, "Phes", 180, random.Random(i))])
        done.append((name, country, p))

    def written():
        return {f.name: sorted(x.get("value") for x in ET.parse(f).getroot().iter("large")
                               if x.get("id") == "db_unique_id") for f in (tmp_path / "by country").iterdir()}

    known = {"Brazil", "Portugal", "Spain"}
    groups, left = cl.split_by_file(done, str(tmp_path), "s", known)
    assert groups == {"Brazil": ["Pulgar", "Neto"], "Portugal": ["Gomes"]} and left == ["Hwang", "Typo"]
    assert written() == {"FMPT Legends - Brazil - s.xml": ["100", "102"], "FMPT Legends - Portugal - s.xml": ["101"]}
    done[1] = ("Gomes", "Spain", done[1][2])                       # moved: his old country's file goes
    cl.split_by_file(done, str(tmp_path), "s", known)
    assert set(written()) == {"FMPT Legends - Brazil - s.xml", "FMPT Legends - Spain - s.xml"}
