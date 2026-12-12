"""Shrink the youth-tab requests of `fm27_part2.py youth` for sending.

Each all-text `updateCells` becomes a `pasteData` (tab separated, PASTE_VALUES),
a fraction of the size; every other request is kept as it is. The order is kept
(the youth step writes bottom-up), so a long file can be sent in chunks in order.

usage: py -X utf8 scripts/part2_compact_youth.py <Country>
       -> work/part2/<Country>/youth_compact/<sheet>.json
"""
import json
import pathlib
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def compact(req):
    uc = req.get("updateCells")
    if not uc or "start" not in uc or uc.get("fields") != "userEnteredValue":
        return req
    lines = []
    for row in uc["rows"]:
        cells = []
        for v in row.get("values", []):
            val = v.get("userEnteredValue", {})
            if set(val) - {"stringValue"}:
                return req
            s = val.get("stringValue", "")
            if "\t" in s or "\n" in s:
                return req
            cells.append(s)
        lines.append("\t".join(cells))
    return {"pasteData": {"coordinate": uc["start"], "data": "\n".join(lines),
                          "delimiter": "\t", "type": "PASTE_VALUES"}}


def main(country):
    src = ROOT / "work" / "part2" / country / "youth"
    out = src.parent / "youth_compact"
    out.mkdir(exist_ok=True)
    for f in sorted(src.glob("*.json")):
        d = json.loads(f.read_text(encoding="utf-8"))
        d["requests"] = [compact(r) for r in d["requests"]]
        (out / f.name).write_text(json.dumps(d, ensure_ascii=False), encoding="utf-8")
        print(f"{f.stem:28} {len(d['requests']):4} requests  {len(json.dumps(d, ensure_ascii=False)):7} bytes")


if __name__ == "__main__":
    main(sys.argv[1])
