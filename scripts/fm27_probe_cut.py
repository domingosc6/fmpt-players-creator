"""Cut named players' changes from the fixed country files into one probe file, in
each file's own order. Usage: py -X utf8 scripts/fm27_probe_cut.py OUT.xml Country:Name[;Name...] ..."""
import csv, os, sys, xml.etree.ElementTree as ET
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out_path = sys.argv[1]
status = list(csv.DictReader(open(os.path.join(ROOT, "legends", "fm27_status.csv"), encoding="utf-8")))
root = None; allrecs = []
for arg in sys.argv[2:]:
    country, names = arg.split(":", 1)
    names = [n.strip() for n in names.split(";")]
    uids = {}
    for n in names:
        hit = [r for r in status if r["file"] == country and r["name"] == n]
        if not hit:
            print("  not found:", country, n); continue
        for h in hit:
            uids[h["uid"]] = (n, h["status"], h["obs"][:120])
    t = ET.parse(os.path.join(ROOT, "..", "FM 27 converted files", "FMPT Legends - %s - target2026.xml" % country))
    if root is None:
        root = t.getroot()
    lst = t.getroot().find('list[@id="db_changes"]')
    # a record the file creates needs its ADDR entry (table 55) first, or the editor
    # shows "<Record not found>" (2026-12-10)
    addr = [r for r in lst if r.find('integer[@id="database_table_type"]') is not None
            and r.find('integer[@id="database_table_type"]').get("value") == "55"
            and any(e.get("id") == "db_unique_id" and e.get("value") in uids for e in r.iter("large"))]
    got = addr + [r for r in lst if (r.find('large[@id="db_unique_id"]') is not None
                                     and r.find('large[@id="db_unique_id"]').get("value") in uids)]
    allrecs.extend(got)
    for u, (n, st, ob) in uids.items():
        k = sum(1 for r in got if r.find('large[@id="db_unique_id"]').get("value") == u)
        print("  %s / %s: %d changes, %s - %s" % (country, n, k, st, ob))
lst = root.find('list[@id="db_changes"]')
for r in list(lst):
    lst.remove(r)
lst.extend(allrecs)
ET.ElementTree(root).write(out_path, encoding="utf-8", xml_declaration=False)
print(out_path, len(allrecs))
