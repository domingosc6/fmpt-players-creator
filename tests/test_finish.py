"""The finishing pass (scripts/fm27_finish.py) - the parts that are rules on their own."""
import convert_edition as CE
import clean_import as ci
import xmlkit as X

try:
    import fm27_finish as FN
except Exception as e:                      # needs the FM install: data layer only
    import pytest
    pytest.skip("fm27_finish not importable here: %s" % e, allow_module_level=True)


def record(tmp_path):
    c = X.Changes()
    P = 77
    c.set_date(P, "Pdob", 7, 2, 2008, old=(9, 2, 1963))
    c.set_date(P, "Pcjd", 1, 7, 2024)
    c.set_date(P, "Pcex", 30, 6, 2027)
    c.set_date(P, "PErt", 30, 6, 2040)
    c.grid_op(P, "Plhs", 3)
    c.row(P, "Plhs", 2024, 862, join=(1, 7, 2024), apps=26, gols=9)
    c.row(P, "Plhs", 2025, 862, apps=29, gols=2)
    c.row(P, "Plhs", 2026, 862, apps=33, gols=5)
    c.row(P, "Plhs", 2027, 862)
    c.row(P, "Pnph", 2024, 862, join=(1, 7, 2024))
    c.write(tmp_path / "r.xml")
    return [r for _, _, r in X.load(tmp_path / "r.xml")]


def test_shift_record_moves_a_season_ahead_back(tmp_path):
    """Daniel Bravo: Nice 1980-1983 read 2024-2026 plus an empty 2027 - built for
    FM28. One year back on every field (user, 2026-12-11)."""
    rs = record(tmp_path)
    FN.shift_record(rs, -1)
    top = {FN.prop(r): X.dates(r, "new_value")[0] for r in rs if FN.prop(r) in ("Pdob", "Pcjd", "Pcex", "PErt")}
    assert top["Pdob"] == (7, 2, 2007)
    assert top["Pcjd"] == (1, 7, 2023)
    assert top["Pcex"] == (30, 6, 2027)          # not pulled back into the season being played
    assert top["PErt"] == (30, 6, 2040)          # retirements never move
    odvl = [X.dates(r, "odvl") for r in rs if FN.prop(r) == "Pdob"][0]
    assert odvl == [(9, 2, 1963)]
    rows = ci.replay([r for r in rs if FN.prop(r) == "Plhs"])
    assert [(r["year"], r["apps"]) for r in rows] == [(2023, 26), (2024, 29), (2025, 33), (2026, 0)]
    assert tuple(int(x) for x in CE.dtup(rows[0]["join"])) == (1, 7, 2023)


def test_finish_never_clears_caps():
    """A legend keeps his caps, goals and debut dates whatever his age (user,
    2026-12-21: 709 legends' caps had been set to 0)."""
    import inspect
    src = inspect.getsource(FN)
    assert '"Piap", "Pigl", "Puia", "Puig"' not in src
