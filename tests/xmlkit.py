"""Build tiny changeset files for the tests: one person, a handful of changes,
in the exact shape the FM editor writes (see CLAUDE.md section 4). Ids are made
up - nothing here comes from a real file."""
import xml.etree.ElementTree as ET

ROW_REC = "1869379180"          # "olvl" record id of a grid row
LIST_ID = "1853322860"          # the "new_value" record id of a list op
COL = {"year": 2036687218, "join": 1785686382, "leave": 1818583414, "apps": 1634758771,
       "gols": 1735355507, "yror": 2037542770, "clid": 1668049252, "team": 1952540013}


def fourcc(name):
    return int.from_bytes(name.encode("latin1"), "big")


def unfourcc(n):
    return int(n).to_bytes(4, "big").decode("latin1")


class Changes:
    def __init__(self, build=3733):
        self.build = build
        self.recs = []
        self._rid = 1000

    def _base(self, uid, prop, table=1, build=None):
        r = ET.Element("record")
        ET.SubElement(r, "integer", id="database_table_type", value=str(table))
        ET.SubElement(r, "large", id="db_unique_id", value=str(uid))
        ET.SubElement(r, "unsigned", id="property", value=str(fourcc(prop)))
        return r

    def _tail(self, r, build=None):
        ET.SubElement(r, "integer", id="version", value=str(build or self.build))
        self._rid += 1
        ET.SubElement(r, "integer", id="db_random_id", value=str(self._rid))
        self.recs.append(r)
        return r

    @staticmethod
    def date(parent, id_, d, m, y):
        return ET.SubElement(parent, "date", id=id_, day=str(d), month=str(m), year=str(y), time="0")

    def addr(self, uid, dcty=2, build=None):
        r = self._base(4294967297, "ADDR", table=55)
        nv = ET.SubElement(r, "record", id="new_value")
        ET.SubElement(nv, "unsigned", id="id", value=LIST_ID)
        ET.SubElement(nv, "integer", id="database_table_type", value="1")
        ET.SubElement(nv, "unsigned", id="dcty", value=str(dcty))
        ET.SubElement(nv, "large", id="db_unique_id", value=str(uid))
        r2 = self._tail(r, build)
        ET.SubElement(r2, "boolean", id="is_client_field", value="true")
        return r2

    def set_date(self, uid, prop, d, m, y, old=(1, 1, 1900), build=None):
        r = self._base(uid, prop)
        self.date(r, "new_value", d, m, y)
        self._tail(r, build)
        self.date(r, "odvl", *old)
        return r

    def set_int(self, uid, prop, value, old=None, build=None):
        r = self._base(uid, prop)
        ET.SubElement(r, "integer", id="new_value", value=str(value))
        self._tail(r, build)
        if old is None:
            ET.SubElement(r, "null", id="odvl")
        else:
            ET.SubElement(r, "integer", id="odvl", value=str(old))
        return r

    def set_string(self, uid, prop, value, build=None):
        r = self._base(uid, prop)
        ET.SubElement(r, "string", id="new_value", value=value)
        self._tail(r, build)
        ET.SubElement(r, "string", id="odvl", value="")
        return r

    def set_club(self, uid, prop, dbid, build=None):
        r = self._base(uid, prop)
        nv = ET.SubElement(r, "record", id="new_value")
        ET.SubElement(nv, "unsigned", id="id", value=LIST_ID)
        ET.SubElement(nv, "large", id="Ttea", value=str(dbid * 4294967297))
        ET.SubElement(nv, "integer", id="DBID", value=str(dbid))
        self._tail(r, build)
        ET.SubElement(r, "null", id="odvl")
        return r

    def grid_op(self, uid, prop, lsop, col=None, value=None, olvl=None, build=None):
        """One grid op. value: int, or ("date", d, m, y), or ("club", dbid).
        olvl: dict of the row the op cites (year, join, leaving, apps, gols, team)."""
        r = self._base(uid, prop)
        nv = ET.SubElement(r, "record", id="new_value")
        ET.SubElement(nv, "unsigned", id="id", value=str(COL[col]) if col else LIST_ID)
        if col:
            if isinstance(value, tuple) and value[0] == "date":
                self.date(nv, "value", *value[1:])
            elif isinstance(value, tuple) and value[0] == "club":
                v = ET.SubElement(nv, "record", id="value")
                ET.SubElement(v, "unsigned", id="id", value=str(COL["team"]))
                ET.SubElement(v, "large", id="Ttea", value=str(value[1] * 4294967297))
                ET.SubElement(v, "integer", id="DBID", value=str(value[1]))
            elif value is None:
                ET.SubElement(nv, "null", id="value")
            else:
                ET.SubElement(nv, "integer", id="value", value=str(value))
        ET.SubElement(nv, "integer", id="lsop", value=str(lsop))
        if olvl is not None:
            o = ET.SubElement(nv, "record", id="olvl")
            ET.SubElement(o, "unsigned", id="id", value=ROW_REC)
            if "team" in olvl:
                t = ET.SubElement(o, "record", id="team")
                ET.SubElement(t, "unsigned", id="id", value=str(COL["team"]))
                ET.SubElement(t, "large", id="Ttea", value=str(olvl["team"] * 4294967297))
            ET.SubElement(o, "integer", id="year", value=str(olvl.get("year", 1900)))
            ET.SubElement(o, "integer", id="yror", value=str(olvl.get("yror", 0)))
            for k in ("apps", "gols"):
                if olvl.get(k) is None:
                    ET.SubElement(o, "null", id=k)
                else:
                    ET.SubElement(o, "integer", id=k, value=str(olvl[k]))
            self.date(o, "join", *olvl.get("join", (1, 1, 1900)))
            self.date(o, "leaving", *olvl.get("leaving", (1, 1, 1900)))
        return self._tail(r, build)

    def row(self, uid, prop, year, club, join=None, leave=None, apps=None, gols=None, build=None):
        """A whole row the way the editor writes it: insert, then one set per cell,
        each citing the row as the previous op left it."""
        st = {"year": 1900}
        self.grid_op(uid, prop, 0, build=build)
        self.grid_op(uid, prop, 1, "year", year, dict(st), build); st["year"] = year
        if join:
            self.grid_op(uid, prop, 1, "join", ("date",) + join, dict(st), build); st["join"] = join
        if leave:
            self.grid_op(uid, prop, 1, "leave", ("date",) + leave, dict(st), build); st["leaving"] = leave
        for k, v in (("apps", apps), ("gols", gols)):
            if v is not None:
                self.grid_op(uid, prop, 1, k, v, dict(st), build); st[k] = v
        self.grid_op(uid, prop, 1, "clid" if prop == "Plhs" else "team", ("club", club), dict(st), build)

    def grid_list(self, uid, prop, rows, build=None):
        """A whole grid in one change (the FM26 editor's bulk add): rows of
        {"team": dbid, "year": y, "join": (d, m, y), "left": (d, m, y), "tjob": n}."""
        r = self._base(uid, prop)
        lst = ET.SubElement(r, "list", id="new_value")
        for row in rows:
            e = ET.SubElement(lst, "record")
            if "team" in row:
                t = ET.SubElement(e, "record", id="team")
                ET.SubElement(t, "unsigned", id="id", value="1952801133")
                ET.SubElement(t, "large", id="Ttea", value=str(row["team"] * 4294967297))
            if "year" in row:
                ET.SubElement(e, "integer", id="year", value=str(row["year"]))
            for k in ("join", "left", "leaving"):
                if k in row:
                    self.date(e, k, *row[k])
            if "tjob" in row:
                ET.SubElement(e, "unsigned", id="tjob", value=str(row["tjob"]))
        return self._tail(r, build)

    def write(self, path, file_build=None):
        root = ET.Element("record")
        ET.SubElement(root, "integer", id="version", value=str(file_build or self.build))
        ET.SubElement(root, "string", id="svvs", value="2620")
        lst = ET.SubElement(root, "list", id="db_changes")
        lst.extend(self.recs)
        ET.ElementTree(root).write(path, encoding="utf-8")
        return path


def load(path):
    """[(uid, property, record)] of a written file, in order."""
    root = ET.parse(path).getroot()
    out = []
    for r in root.find('.//list[@id="db_changes"]'):
        p = r.find('unsigned[@id="property"]')
        u = r.find('large[@id="db_unique_id"]')
        out.append((u.get("value") if u is not None else None, unfourcc(p.get("value")) if p is not None else None, r))
    return out


def dates(rec, id_):
    return [(int(e.get("day")), int(e.get("month")), int(e.get("year"))) for e in rec.iter("date") if e.get("id") == id_]
