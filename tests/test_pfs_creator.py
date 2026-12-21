"""The creator on the players-for-script rows (user, 2026-12-19): negative PA only, merged
into the file whose Part 2 put the player on the sheet."""
import json
import xml.etree.ElementTree as ET

import fm27_pfs_creator as P


def code(name):
    return str(int.from_bytes(name.encode("latin1"), "big"))


def change(uid, prop, table=1):
    return ET.fromstring('<record><integer id="database_table_type" value="%d"/><large id="db_unique_id" value="%s"/>'
                         '<unsigned id="property" value="%s"/></record>' % (table, uid, code(prop)))


def test_only_rows_with_a_negative_pa_run():
    assert P.negative_pa({"PA": "-75"}) and not P.negative_pa({"PA": "140"}) and not P.negative_pa({"PA": ""})


def test_each_row_goes_to_the_country_whose_part2_wrote_it(tmp_path):
    for c, dbid in (("Spain", "1"), ("Netherlands", "2"), ("Spain", "2")):
        d = tmp_path / c
        d.mkdir(exist_ok=True)
        f = d / "plan.json"
        old = json.loads(f.read_text()) if f.exists() else {"pfs": {"Espanha": []}}
        old["pfs"]["Espanha"].append(["PL", "x", "ESP", 1, 2025, "", dbid, "", 70, -7, 70, 70, 25, "1/1/2008"])
        f.write_text(json.dumps(old))
    owners = P.plan_owners(str(tmp_path), {"Portugal": [["PL", "y", "POR", 1, 2025, "", "3", ""]]})
    rows = [("Espanha", {"Exists": k, "Name": k}) for k in ("1", "2", "3", "3", "4")]
    by, unsettled, unmapped = P.assign(rows, owners, settled={})
    assert [r["Exists"] for _, r in by["Spain"]] == ["1"]
    assert [r["Exists"] for _, r in by["Portugal"]] == ["3"]          # once, though the sheet has him twice
    assert [(r["Exists"], cs) for _, r, cs in unsettled] == [("2", ["Netherlands", "Spain"])]
    assert [r["Exists"] for _, r in unmapped] == ["4"]
    by, unsettled, _ = P.assign(rows, owners, settled={"2": "Spain"})  # the user's answer settles it
    assert not unsettled and [r["Exists"] for _, r in by["Spain"]] == ["1", "2"]


def test_the_creator_replaces_only_what_it_owns():
    """A parked player Portugal cleared in FM26: club and retirement are the creator's,
    his CA and Ptaj stay; type and retirement go first, the rest last."""
    mine = [change("7", "Pcti"), change("7", "PErt"), change("7", "PCAB"), change("7", "Ptaj"),
            change("8", "Pcti"), change("7", "Pcti", table=3)]
    cre = [change("7", "Pcti"), change("7", "PErt"), change("7", "Plhs")]
    out, removed, skipped = P.merge(mine, cre)
    assert removed == 2
    assert out == [cre[1], mine[2], mine[3], mine[4], mine[5], cre[0], cre[2]]


def test_a_date_of_birth_the_creator_did_not_write_stays():
    mine = [change("7", "Pdob")]
    out, removed, _ = P.merge(mine, [change("7", "Pcti")])
    assert removed == 0 and out[0] is mine[0]


def test_a_player_whose_career_the_file_has_is_never_merged_again():
    """User, 2026-12-21: Diego Llorente, Mariano, Jese already have a playing history in
    Spain's file; the creator's changes for them are left out, the file's stay."""
    mine = [change("7", "Plhs"), change("7", "Pcti"), change("8", "Pcti")]
    cre = [change("7", "Plhs"), change("7", "Pcti"), change("8", "Plhs")]
    out, removed, skipped = P.merge(mine, cre)
    assert skipped == {"7"} and removed == 1
    assert out == [mine[0], mine[1], cre[2]]


def test_the_created_column():
    assert P.created_value({"Spain"}) == "Yes (Spain)" and P.created_value(set()) == "No"
    assert P.created_value({"Spain", "England"}) == "Yes (England, Spain)"
    assert P.already_created({"Created": "Yes (Spain)"}) and not P.already_created({"Created": "No"})
    assert not P.already_created({})


def test_a_row_marked_created_is_not_run(tmp_path):
    (tmp_path / "Espanha.csv").write_text("Name,PA,Exists,Created\na,-70,1,Yes (Spain)\nb,-70,2,No\nc,-70,3,\n",
                                          encoding="utf-8")
    _, rows = P.read_tabs(str(tmp_path))
    assert [r["Name"] for _, r in rows] == ["b", "c"]


def test_a_recreated_player_is_found_under_his_new_id():
    """Vincent Manuba: FM27 lost his id, the creator made him a new record."""
    by_key = {"Vincent Manuba|2023": "3865476611421086878"}
    assert P.row_uids({"Exists": "2000171013", "Name": "Vincent Manuba", "Season": "2023"}, by_key) == \
        [2000171013 * P.UNIQ, 3865476611421086878]
    assert P.row_uids({"Exists": "N", "Name": "x", "Season": "1"}, by_key) == []
