"""The delete-later run (user, 2026-12-17): listed squad players out, legends never."""
import fm27_delete_later as DL


def test_only_what_still_matches_the_list_goes():
    want = {"1": ("Listed", {3}), "2": ("Legend", {3}), "3": ("Edited since", {3}), "4": ("Gone", {3})}
    drop, gone, left = DL.choose(want, {"1": 3, "2": 3, "3": 7}, kept={"2"})
    assert drop == {"1"} and gone == {"4"} and {u for u, _ in left} == {"2", "3"}


def test_listed_by_file_and_record_id():
    e = {"file": "Spain", "name": "X", "dbid": 2, "changes": {"Pcti:-": 1, "PErt": 2}}
    assert DL.listed([e]) == {"Spain": {str(2 * 4294967297): ("X", {3})}}


def test_a_created_record_goes_with_its_creation():
    """A legend removed by decision leaves no ADDR behind: an empty person otherwise."""
    import xml.etree.ElementTree as ET
    def change(uid, prop, adds=""):
        new = '<record id="new_value"><large id="db_unique_id" value="%s"/></record>' % adds if adds else ""
        return ET.fromstring('<record><large id="db_unique_id" value="%s"/><unsigned id="property" value="%s"/>%s</record>'
                             % (uid, prop, new))
    grid = [change("9", DL.ADDR, "1"), change("9", DL.ADDR, "2"), change("1", "5"), change("2", "5")]
    left = DL.without(grid, {"1"})
    assert left == [grid[1], grid[3]]


def test_a_kept_legend_is_changed_by_his_own_file_alone():
    """Belgium retired Lukebakio, kept in Portugal (user, 2026-12-17). More than five
    changes is real work: left for the user."""
    have = {"lukebakio": 3, "mine": 3, "nobody's": 3, "big": 9}
    drop, more = DL.small_changes(have, here={"mine"}, elsewhere={"lukebakio", "big"})
    assert drop == {"lukebakio"} and more == {"big"}
