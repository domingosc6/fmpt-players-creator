"""work/squad_sheets/<title>.xlsx -> the Sheets API dump shape fm27_sheet_clubs.py reads.

    py -X utf8 scripts/xlsx_to_dump.py "work/squad_sheets/<title>.xlsx" work/<country>_squad_sheet_raw.json
"""
import json, sys, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "placements"))
import xlsx_read

src, dst = sys.argv[1], sys.argv[2]
sheets = []
for title, cells in xlsx_read.read(src).items():
    nr = max([r for r, c in cells] or [0])
    nc = max([c for r, c in cells] or [0])
    rows = []
    for r in range(1, nr + 1):
        vals = [{"formattedValue": str(cells[(r, c)])} if cells.get((r, c)) not in (None, "") else {}
                for c in range(1, nc + 1)]
        rows.append({"values": vals})
    sheets.append({"properties": {"title": title}, "data": [{"rowData": rows}]})
json.dump({"sheets": sheets}, open(dst, "w", encoding="utf-8"), ensure_ascii=False)
print(src, len(sheets), "tabs")
