"""Each FM26 city's nation, so a city of birth is matched in the country he
was born in (Luanda is the Angolan one, not the Kenyan town; Brazil's cities
are named "Rio de Janeiro (RJ)").

client_db.dat, read with `fm_db_world.sections` (Python 3.14, zstd):
  table 2    cities, 43-byte rows from offset 12: lat f32 @3, lon f32 @7,
             nation INDEX u16 @12, DBID @36 (Porto, Lisboa, Viseu: 162)
  table 11   nations, rows [index][DBID][DBID] (162 -> 788 Portugal,
             189 -> 1651 Brazil, 30 -> 35 Mozambique)
Found 2026-10-08. `refresh()` decodes once into cache/fm26_city_nation.json.

City NAMES come from 2600_fm/lang_db.dat (scripts/fill_city_of_birth.py
`fm26_cities`), cached the same way in cache/fm26_cities.json.
"""
import json
import os
import struct
import subprocess
import sys

import fm26_install

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "cache", fm26_install.cache_name("fm26_city_nation.json"))
CITIES = os.path.join(HERE, "cache", fm26_install.cache_name("fm26_cities.json"))
DB_DIR = fm26_install.db_dir()
# FM26 keeps the language tables in 2600_fm next to 2620_fm; FM27 in its own folder
LANG_DB = (os.path.join(os.path.dirname(os.path.dirname(DB_DIR)), "2600", "2600_fm", "lang_db.dat")
           if fm26_install.EDITION == 26 else os.path.join(DB_DIR, "lang_db.dat"))
CITY_TABLE, NATION_TABLE, ROW, START = 2, 11, 43, 12


def _build():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
    sys.path.insert(0, HERE)
    import fm_db_world
    from fm26_leagues import index_map
    secs = fm_db_world.sections(os.path.join(DB_DIR, "client_db.dat"))
    nations = index_map(secs[NATION_TABLE])
    s = secs[CITY_TABLE]
    count = struct.unpack_from("<I", s, 8)[0]
    out = {}
    for i in range(count):
        o = START + ROW * i
        nation_i = struct.unpack_from("<H", s, o + 12)[0]
        dbid = struct.unpack_from("<I", s, o + 36)[0]
        if nation_i in nations:
            out[str(dbid)] = nations[nation_i]
    json.dump(out, open(CACHE, "w"))


def _build_cities():
    sys.path.insert(0, os.path.join(os.path.dirname(HERE), "scripts"))
    from fill_city_of_birth import fm26_cities
    data = fm26_cities(LANG_DB)
    json.dump(data, open(CITIES, "w", encoding="utf-8"), ensure_ascii=False)


def refresh():
    subprocess.run(fm26_install.zstd_python() + [os.path.abspath(__file__), "--build"], check=True)


def cities():
    """{city DBID (str): name} for every FM26 city."""
    if not os.path.exists(CITIES):
        subprocess.run(fm26_install.zstd_python() + [os.path.abspath(__file__), "--build-cities"],
                       check=True)
    return json.load(open(CITIES, encoding="utf-8"))


_DATA = None


def city_nation(dbid):
    """The nation DBID of an FM26 city, or None."""
    global _DATA
    if _DATA is None:
        if not os.path.exists(CACHE):
            refresh()
        _DATA = json.load(open(CACHE))
    return _DATA.get(str(dbid))


if __name__ == "__main__" and "--build" in sys.argv:
    _build()
if __name__ == "__main__" and "--build-cities" in sys.argv:
    _build_cities()
