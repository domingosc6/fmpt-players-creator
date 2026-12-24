"""Fix an FM27 converted file against the FM27 database (Part 1 of the FM27 work).

The converter (`--offset 1 --from-season 2025`) only moves dates. Between FM26 and
FM27 the DATABASE moved too: people were dropped, players were turned into staff,
and current players changed clubs. A change on a person the database no longer has,
or no longer has as a player, silently does nothing. This script finds every legend
in a converted file that FM27 broke, fixes what can be fixed in the file itself, and
records a status per legend.

    py scripts/fm27_fix.py "../FM 27 converted files/FMPT Legends - Portugal - target2026.xml"

The file is fixed IN PLACE (user, 2026-11-13); the unfixed one is kept as
`old/<name> - unfixed.xml` next to it. Statuses go to legends/fm27_status.csv.

What a legend is: a created record, a record with a playing history in the file, or
one the file turns into a player. Everything else a file does to real people - the
retirements and released contracts that clear surplus players out of squads - is a
squad matter (Part 2) and is not touched here.

Per REAL legend (a created record is its own person and FM27 cannot break it):

  missing     FM27 does not have the person. When FM26 did not have him either, the
              legend was already broken in FM26, unless an FM26 pass copied him onto
              a created record (rebuild_lost_records: 151 of 242 in Portugal) or the
              Legends Creator recreated him (same date of birth); those are left
              alone. The rest are RECREATED: a fresh created id from
              creator/ids.json, an ADDR row, every change of his moved onto it, and
              what a created person lacks and the file does not say - name, positions,
              attributes - taken from the FM name index and from FM26's database.
  staff       FM27 has him as a non-player and the file never makes him a player
              (Adrien Silva). The type change is put FIRST among his changes - the
              editor refuses attributes and positions on a non-player, and a type
              change resets them - then his retirements are cleared, then the
              positions and attributes the file does not state are taken from FM26
              when FM26 still had him as a player.
  history     EVERY real legend's playing history and club spells are rebuilt, not
              patched: the converter's real-record rebuild (CLAUDE.md 5e) is run on
              the FM26 file straight to 2026, so the author's relabels are read against
              the rows he saw and every kept row is placed by his DOMINANT shift (Abel
              Ruiz: a slip that put two seasons on one year comes out right), then the
              grid is Cleared and written fresh - which also removes the seasons FM27's
              database added (Abdu Conte at Casa Pia). Spells are derived from that
              career. Past transfers are cleared (user, 2026-11-13).
  birth       Where the file sets no date of birth: FM26's date moved by the years the
              legend's career sits after the real one, matched season by season on
              club, appearances and goals (Marco Baixinho +15 -> 2004), never a flat +1.
  club        Where the file sets none: the Drive squad sheet's (work/<country>_sheet_clubs.json,
              a namesake settled by the club in his own career - Ricardo Velho is
              Farense), else his open club spell; contract dates written after it.
  PA          A player under 21 on 1 July 2026 with a fixed PA gets the negative code
              whose range middle is closest to PA - 5 (Heldon 130 -> -7). Born in 2005
              or later until 2026-12-21, which took legends of 21 (Pele, George Best).
  manual      Flagged, not fixed: a profile whose attributes were last written before
              FM24, and a created career the converter never rebuilt (Acacio).
  positions   Written 20s first: the editor rates a new player 20 at centre back the
              moment another position is set while none is at 20 (Adrien Silva).

Byte layout of a people_db record, FM26 and FM27 alike (learned 2026-11-13 from the
first-touch odvl of every FM26-authored change in six files, people FM26 had as
players only - 100% agreement on every property below):
  4        person type (1 non-player, 2 player, 3 both)
  36..49   position ratings, 1-20, in the order of POSITIONS
  50..103  the 54 attributes, the FM18 layout moved by 6 (ATTRIBUTES)
CA, PA and the reputations are 16-bit fields near the start whose order is not
settled, so they are never read from the database: a recreated or restored player
keeps the file's own, and his status says so when the file has none.
"""
import argparse
import copy
import csv
import datetime
import json
import os
import random
import re
import shutil
import struct
import sys
import unicodedata
import zlib
from collections import Counter, defaultdict
import xml.etree.ElementTree as ET

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "creator"))
import convert_edition as c          # noqa: E402
import fm_db_people                  # noqa: E402
import fm_names                      # noqa: E402
import fm26_install                  # noqa: E402
import fm26_history                  # noqa: E402
import fm27_membership as M          # noqa: E402
import fm27_sheets                   # noqa: E402
import paths                         # noqa: E402
import fm26_people                   # noqa: E402
import name_rebuilt_records as nrr   # noqa: E402
import rebuild_lost_records as rlr   # noqa: E402
import build                         # noqa: E402
import progress                      # noqa: E402

S = 4294967297
SEASON = 2026                       # FM27's current season, 2026/27
IDS = os.path.join(ROOT, "creator", "ids.json")
STATUS = os.path.join(ROOT, "legends", "fm27_status.csv")
STATUS_COLS = ["file", "uid", "dbid", "name", "kind", "role", "status", "obs"]
# a match official's own attributes (referees): such a record is not a squad member
OFFICIAL_PROPS = {"Oref", "Ocra", "Opta", "Octi", "Ocar", "Orep"}

POSITIONS = ["Pgoa", "Pdls", "Pdce", "Pdrs", "Pdmc", "Pmls", "Pmce", "Pmrs",
             "Paml", "Pamc", "Pamr", "Pace", "Pwbl", "Pwbr"]            # offsets 36..49
ATTRIBUTES = ["PDcr", "PDdr", "PDfn", "PDhd", "PDls", "PDmr", "PDmv", "PDps", "PDpn", "PDtk",
              "PDvs", "PDhn", "PDae", "PDca", "PDcm", "PDkc", "PDth", "PDan", "PDdc", "PDoo",
              "PDpt", "PDrf", "PDft", "PDtc", "PDlf", "PDri", "PDfl", "PDcs", "PDtm", "PDwr",
              "PDlt", "PDec", "PDro", "PDtp", "PDac", "PDfk", "PDst", "PDsm", "PDpc", "PDjm",
              "PDld", "PDdt", "PDbl", "PDbr", "PDcy", "PDag", "PDal", "PDim", "PDij", "PDvt",
              "PDnf", "PDde", "PDcp", "PDcc"]                             # offsets 50..103

# the 8 personality values in the order a people_db record keeps them
PERSONALITY = ["Pada", "Pamb", "Ploy", "Ppre", "Ppro", "Pspo", "Ptem", "Pcvy"]
LANG_COL, PROF_COL = "1818324583", "1886547814"      # "lang", "prof" columns of PElg


def language_ops(uid, langs, rng):
    """The languages grid (PElg) in the shape the FM27 editor writes it (user's
    probe, 2026-11-13): insert a row, set its language, then its fluency - each
    cell op citing the row as it then stands (a new row reads prof 10, proe 2)."""
    ops = []
    for lang, prof in langs:
        nv = ET.Element("record", id="new_value")
        ET.SubElement(nv, "integer", id="lsop", value="0")
        ops.append(build.grid_wrap(uid, "PElg", nv, rng))
        nv = ET.Element("record", id="new_value")
        ET.SubElement(nv, "unsigned", id="id", value=LANG_COL)
        v = ET.SubElement(nv, "record", id="value")
        ET.SubElement(v, "large", id="lang", value=str(lang * S))
        ET.SubElement(v, "integer", id="DBID", value=str(lang))
        ET.SubElement(nv, "integer", id="lsop", value="1")
        o = ET.SubElement(nv, "record", id="olvl")
        ET.SubElement(o, "null", id="lang")
        ET.SubElement(o, "integer", id="prof", value="10")
        ET.SubElement(o, "boolean", id="csln", value="false")
        ET.SubElement(o, "integer", id="proe", value="2")
        ops.append(build.grid_wrap(uid, "PElg", nv, rng))
        if prof != 10:
            nv = ET.Element("record", id="new_value")
            ET.SubElement(nv, "unsigned", id="id", value=PROF_COL)
            ET.SubElement(nv, "integer", id="value", value=str(prof))
            ET.SubElement(nv, "integer", id="lsop", value="1")
            o = ET.SubElement(nv, "record", id="olvl")
            lr = ET.SubElement(o, "record", id="lang")
            ET.SubElement(lr, "large", id="lang", value=str(lang * S))
            ET.SubElement(o, "integer", id="prof", value="10")
            ET.SubElement(o, "boolean", id="csln", value="false")
            ET.SubElement(o, "integer", id="proe", value="2")
            ops.append(build.grid_wrap(uid, "PElg", nv, rng))
    return ops


# the Comparativo legend, in the order the sheet lists it (user, 2026-11-13)
GREEN, ORANGE, YELLOW, RED, BLUE, PURPLE, PINK = (
    "green", "orange", "yellow", "red", "blue", "purple", "pink")


# ------------------------------------------------------------- databases ----

def dob_pos17(r):
    """FM17's date of birth: after the full-name string (u32 length + UTF-8),
    whose name ids before it are not zero-padded as FM24+'s are. A person
    named only by name-table ids has a zero-length string (Fernando Prass): the
    date then follows at once, and is accepted when the bytes after it read as a
    birth block (a nation row under 300, an ethnicity under 13)."""
    def sane(at):
        # a real birth block: a plausible year, a nation row under 300 and eight
        # personality values of 0-20, FM17 leaving unset ones at 0 (Avelino and
        # Vitor read a date at a name id first - born 2015 and 1900, personality
        # 68, 128, 117 - and came out Algerian, 2026-11-14)
        if at + 23 > len(r):
            return False
        doy, y = struct.unpack_from("<HH", r, at)
        return 1850 <= y <= 2010 and y != 1900 and 1 <= doy <= 366 \
            and struct.unpack_from("<I", r, at + 7)[0] < 300 \
            and all(v <= 20 for v in r[at + 11:at + 19]) and any(r[at + 11:at + 19])
    for i in range(16, len(r) - 30):
        n = struct.unpack_from("<I", r, i)[0]
        if n == 0 and struct.unpack_from("<I", r, i - 12)[0] not in (0, 0xFFFFFFFF):
            if sane(i + 4):
                return i + 4
            continue
        if not 2 <= n <= 90 or i + 4 + n + 4 > len(r):
            continue
        nm = r[i + 4:i + 4 + n]
        if min(nm) < 32:
            continue
        try:
            t = nm.decode("utf-8")
        except UnicodeDecodeError:
            continue
        if not any(ch.isalpha() for ch in t):
            continue
        if sane(i + 4 + n):
            return i + 4 + n
    return -1


def dob_pos(rec):
    """Offset of the date of birth (u16 day of year, u16 year) in a people_db
    record: it follows the full-name string (u32 length + UTF-8), itself after
    four u32 name ids. -1 when no such block is found."""
    for i in range(len(rec) - 24):
        if rec[i] or rec[i + 5] or rec[i + 10] or rec[i + 15]:
            continue
        n = struct.unpack_from("<I", rec, i + 16)[0]
        if n > 120 or i + 20 + n + 4 > len(rec):
            continue
        name = rec[i + 20:i + 20 + n]
        if n and min(name) < 32:
            continue
        try:
            name.decode("utf-8")
        except UnicodeDecodeError:
            continue
        doy, year = struct.unpack_from("<HH", rec, i + 20 + n)
        # FM27's youngest players were born in 2011 (Kevin Ca at FC Porto); a
        # 2015 cap left every one of them with no date of birth (2026-11-15)
        if 1850 <= year <= 2013 and year != 1900 and 1 <= doy <= 366:
            return i + 20 + n
    return -1


def dob_pos_sig(rec):
    """FM26/27 people whose name ids defeat both other readers (Antef Tsoungui,
    Roland Galcik, Peixinho - 10 at the Portuguese clubs, 2026-11-16): a date
    followed 12 bytes later by 03 01 and, at +18, a plausible nation id. Taken
    only when exactly one place in the record fits. On 2,441 ordinary records
    it agreed with dob_pos 2,415 times, disagreed twice, found nothing 24."""
    hits = []
    for at in range(len(rec) - 24):
        if rec[at + 12] != 3 or rec[at + 13] != 1:
            continue
        doy, y = struct.unpack_from("<HH", rec, at)
        if 1850 <= y <= 2013 and y != 1900 and 1 <= doy <= 366 and 0 < struct.unpack_from("<I", rec, at + 18)[0] < 200000:
            hits.append(at)
    return hits[0] if len(hits) == 1 else -1


def dob_pos_ff(rec):
    """FM27 people whose full-name string follows ff ff ff ff 00 instead of the
    name ids (often an EMPTY string): the date right after the string, taken when
    a plausible nation id sits at +18 and exactly one place fits. Found on the
    nine parked players no other reader could date (Glen Kamara, Mammana, Sutormin;
    2026-12-12): all eight Wikipedia dates exact, every nation right. On 13,735
    players dob_pos reads it agreed 12,604 times, disagreed 19, found nothing
    1,112; it dates 944 of the 1,175 dob_pos misses."""
    hits, k = set(), rec.find(b"\xff\xff\xff\xff\x00")
    while k >= 0:
        if k + 9 <= len(rec):
            n = struct.unpack_from("<I", rec, k + 5)[0]
            at = k + 9 + n
            if n <= 120 and at + 22 <= len(rec):
                name = rec[k + 9:at]
                try:
                    ok = (not n or min(name) >= 32) and name.decode("utf-8") is not None
                except UnicodeDecodeError:
                    ok = False
                if ok:
                    doy, y = struct.unpack_from("<HH", rec, at)
                    if 1850 <= y <= 2013 and y != 1900 and 1 <= doy <= 366 \
                            and 0 < struct.unpack_from("<I", rec, at + 18)[0] < 200000:
                        hits.add(at)
        k = rec.find(b"\xff\xff\xff\xff\x00", k + 1)
    return hits.pop() if len(hits) == 1 else -1


def dob_pos_any(rec):
    """dob_pos, else FM17's string-and-date scan: FM27 writes some people with
    name ids whose bytes defeat dob_pos's zero test (Abraham Marcus, Samuel Lino,
    Schjelderup), though the date still follows the full-name string; else
    dob_pos_sig; else dob_pos_ff. Returns (offset, found by a fallback)."""
    i = dob_pos(rec)
    if i >= 0:
        return i, False
    i = dob_pos17(rec)
    if i < 0:
        i = dob_pos_sig(rec)
    return (i if i >= 0 else dob_pos_ff(rec)), True


_NAME_TABLES = {}


def name_tables(ed):
    """(first names, second names, common names) of a release, from server_db.dat:
    three tables of (id u32, length u32, UTF-8) entries numbered from 0, in that
    order (FM27: 321,665 / 644,956 / 96,549 - Tinaia is common name 48928).
    Cached in creator/cache."""
    if ed in _NAME_TABLES:
        return _NAME_TABLES[ed]
    import pickle
    cache = os.path.join(ROOT, "creator", "cache", "fm%d_name_tables.pkl" % ed)
    if os.path.exists(cache):
        _NAME_TABLES[ed] = pickle.load(open(cache, "rb"))
        return _NAME_TABLES[ed]
    from compression import zstd
    raw = open(os.path.join(fm26_install.db_dir(ed), "server_db.dat"), "rb").read()
    magic = bytes.fromhex("28b52ffd")
    data, parts = raw[raw.find(magic):], []
    while data:
        k = data.find(magic)
        if k < 0:
            break
        dz = zstd.ZstdDecompressor()
        parts.append(dz.decompress(data[k:]))
        data = dz.unused_data
    buf = b"".join(parts)
    tables, p = [], 0
    while len(tables) < 3:
        q = buf.find(b"\x00\x00\x00\x00", p)
        if q < 0 or q > len(buf) - 16:
            break
        p = q + 1
        if not 1 <= struct.unpack_from("<I", buf, q + 4)[0] <= 60:
            continue
        r, t = q, []
        while True:
            try:
                i, ln = struct.unpack_from("<II", buf, r)
            except struct.error:
                break
            if i != len(t) or ln > 120:
                break
            t.append(buf[r + 8:r + 8 + ln].decode("utf-8", "replace"))
            r += 8 + ln
        if len(t) > 1000:
            tables.append(t)
            p = r
    _NAME_TABLES[ed] = tuple(tables) if len(tables) == 3 else None
    pickle.dump(_NAME_TABLES[ed], open(cache, "wb"))
    return _NAME_TABLES[ed]


class Edition:
    """One release database: person types and the player block, by DBID."""

    # Where each field sits. FM26 and FM27 share a layout; FM24 (2430) has every
    # fixed field one byte earlier, no body type (it still had weight), and 4 bytes
    # fewer between the skin tone and the nationality. FM24 checked against the
    # first-touch odvl of every FM24-built change on an FM24 player in three files
    # (3372 of 3372 positions and attributes) and against FM26's record of the
    # same 1434 players for the birth block (2026-11-13).
    LAYOUT = {26: dict(pos=36, attr=50, height=132, body=134, eth=5, skin=8, nation=17, pers=21, city=33),
              # FM27's birth block is one byte longer after the skin tone: nation +18,
              # personality +22, city +34 (against FM26's record of the same 3994
              # people: 99.6%, 98.7%, 94.8%; ethnicity +5 and skin +8 unchanged)
              27: dict(pos=36, attr=50, height=132, body=134, eth=5, skin=8, nation=18, pers=22, city=34),
              24: dict(pos=35, attr=49, height=133, body=None, eth=5, skin=8, nation=13, pers=17, city=29),
              # FM17 (2026-11-14): the FM18 layout. Positions and attributes against
              # FM17-built odvl (every one of the 68 properties peaks at its offset);
              # the birth block against FM24's record of the same 2940 people:
              # nation row +7 (97%), ethnicity +4 (88%), personality +11 (81%), city
              # row +19 (83%), skin +6 (68% - it changes between editions), height
              # 121. Nation and city are ROW numbers, turned into DBIDs by the
              # release's own world tables (fm_db_world).
              17: dict(pos=30, attr=44, height=121, body=None, eth=4, skin=6, nation=7, pers=11, city=19,
                       rows=True)}

    def __init__(self, ed):
        self.ed = ed
        self.lay = self.LAYOUT[17 if ed < 20 else 24 if ed < 26 else 26 if ed == 26 else 27]
        self.db = fm_db_people.PeopleDB(fm26_install.db_dir(ed),
                                        cache=os.path.join(ROOT, "work", "fm%d_people.pkl" % ed))
        self.world = None
        if self.lay.get("rows"):
            import fm_db_world
            self.world = fm_db_world.WorldDB(fm26_install.db_dir(ed))
        self.dob_at = (lambda r: (dob_pos17(r), False)) if ed < 20 else dob_pos_any

    def has(self, d):
        return d in self.db.prows

    def type(self, d):
        return self.db.people[self.db.prows[d][0] + 4] if d in self.db.prows else None

    def player_block(self, d):
        """{property: value} for positions and attributes, or {} for a non-player."""
        if self.type(d) not in (2, 3):
            return {}
        s = self.db.prows[d][0]
        rec = self.db.people
        out = {p: rec[s + self.lay["pos"] + i] for i, p in enumerate(POSITIONS)}
        # a goalkeeper's rating sits one byte BEFORE the block (FM24/26/27 alike:
        # Marafona, Antonio Filipe, Pedro Trigueira read 20 there and 1s after);
        # the attributes do not move (FM26 odvl, 212 of 225 at the usual offset)
        before = rec[s + self.lay["pos"] - 1]
        if max(out.values()) < 15 and 15 <= before <= 20:
            out["Pgoa"] = before
        out.update({p: rec[s + self.lay["attr"] + i] for i, p in enumerate(ATTRIBUTES)})
        return {p: v for p, v in out.items() if v}

    def names(self, d):
        """{Pfna, Psna, Pcna, Pfln} the database holds for d: three name ids (a
        flag byte and a u32 each) and then the full-name string, which ends where
        the date of birth starts."""
        if d not in self.db.prows:
            return {}
        tabs = name_tables(self.ed)
        s, e = self.db.prows[d]
        rec = self.db.people[s:e]
        # not dob_pos_sig's date: it is right, but those records lay their name
        # ids out differently and the ids read here come out as strangers'
        # (Goncalo Paciencia as "Carpegianni Bruno", 2026-11-16)
        i = dob_pos(rec)
        if i < 0:
            i = dob_pos17(rec)
        if not tabs or i < 0:
            return {}
        for k in range(i - 4, max(15, i - 140), -1):
            if k + 4 + struct.unpack_from("<I", rec, k)[0] == i:
                break
        else:
            return {}
        out = {"Pfln": rec[k + 4:i].decode("utf-8", "replace")}
        for j, prop in enumerate(("Pfna", "Psna", "Pcna")):
            x = struct.unpack_from("<I", rec, k - 15 + 5 * j)[0]
            if x < len(tabs[j]):
                out[prop] = tabs[j][x]
        return {k_: v for k_, v in out.items() if v}

    def ca_pa(self, d):
        """(CA, PA): i16 at bytes 11 and 13 in every release read here."""
        if d not in self.db.prows:
            return None, None
        return struct.unpack_from("<hh", self.db.people, self.db.prows[d][0] + 11)

    def contract_club(self, d):
        """The club holding his contract: i32 at byte 31 (FM26 and FM27). A player out
        on loan is still his parent club's here, while the name index files him under
        the loan club (Lamine Ballo: Inter here, AlbinoLeffe in the index). Checked
        2026-12-21 against the club Part 2 judged 10,059 players at: 8,192 the same,
        most of the rest a B side's id or a loan."""
        if d not in self.db.prows:
            return None
        return struct.unpack_from("<i", self.db.people, self.db.prows[d][0] + 31)[0]

    CAPS_ANCHOR = bytes.fromhex("ffffbf00ea07bf00ea070000ffffffff")

    def intl_caps(self, d):
        """(caps, goals, youth caps, youth goals) - Piap, Pigl, Puia, Puig. FM27
        only: the block sits 64 bytes after a fixed run that every FM27 player
        record holds exactly once (521,497 of 521,497); probe file 2026-11-16,
        Ronaldo 230/146/10/3 exact. None when the run is not there."""
        if d not in self.db.prows:
            return None
        s, e = self.db.prows[d]
        i = self.db.people.find(self.CAPS_ANCHOR, s, e)
        if i < 0 or i + 70 > e:
            return None
        return struct.unpack_from("<HHBB", self.db.people, i + 64)

    def height(self, d):
        """Height in cm, byte 132 (user's examples 2026-11-13: Cicero 189, Adrien
        Silva 175, Baba 182 - all three exact). Byte 134 is the body type, 1
        ectomorph to 5 endomorph, but its property is not known yet."""
        if d not in self.db.prows:
            return None
        h = self.db.people[self.db.prows[d][0] + self.lay["height"]]
        return h if 120 <= h <= 230 else None

    def home_grown(self, d):
        """(club DBIDs, nation DBIDs) of his home-grown status. Each is a 16-byte
        reference entry - row index, DBID, then 00 00, a kind (01 club, 08 nation),
        48 / 46, and 01 ff 00 ff. Verified on Cicero (Braga + Portugal), Adrien
        Silva (Sporting + Portugal), Heldon (Cape Verde + Portugal) and Gyokeres
        (Brommapojkarna + Sweden). A club entry can also come in a short form that
        is not read (Baba's Jeanne d'Arc), so a club list may come up short."""
        if d not in self.db.prows or self.world:
            return [], []              # FM17's home-grown entries are not decoded
        s, e = self.db.prows[d]
        r = self.db.people[s:e]
        clubs, nations = [], []
        for i in range(8, len(r) - 8):
            if r[i:i + 2] == b"\x00\x00" and r[i + 4:i + 8] == b"\x01\xff\x00\xff":
                dbid = struct.unpack_from("<I", r, i - 4)[0]
                if (r[i + 2], r[i + 3]) == (1, 0x48):
                    clubs.append(dbid)
                elif (r[i + 2], r[i + 3]) == (8, 0x46):
                    nations.append(dbid)
        return clubs, nations

    def birth_block(self, d):
        """What follows the date of birth: ethnicity, skin tone, nationality DBID,
        the 8 personality values and the birth city DBID (offsets in LAYOUT).
        Checked on Baba (Senegal), Adrien Silva (Portugal), Heldon (Cape Verde) and
        Cicero; personality and skin against first-touch odvl in five files (user's
        probe, 2026-11-13). The date is the one right after the full-name string:
        searching the record for the date's bytes finds an earlier field holding
        the same value for some people and read garbage there."""
        if d not in self.db.prows:
            return None
        s, e = self.db.prows[d]
        r = self.db.people[s:e]
        i, loose = self.dob_at(r)
        L = self.lay
        if i < 0 or i + L["city"] + 4 > len(r):
            return None
        nation = struct.unpack_from("<I", r, i + L["nation"])[0]
        city = struct.unpack_from("<I", r, i + L["city"])[0]
        pers = r[i + L["pers"]:i + L["pers"] + 8]
        if loose and 0 in pers:
            return None                # a fallback date that reads no personality was misread
        if self.world:
            nation = (self.world.nation(nation) or {}).get("dbid") or 0
            city = (self.world.city(city) or {}).get("dbid") or 0
        return {"Peth": r[i + L["eth"]], "Pskt": r[i + L["skin"]],
                "nation": nation,
                "personality": dict(zip(PERSONALITY, r[i + L["pers"]:i + L["pers"] + 8])),
                "city": city}

    def dob(self, d):
        """(day, month, year) of birth in this database, or None."""
        if d not in self.db.prows:
            return None
        s, e = self.db.prows[d]
        r = self.db.people[s:e]
        i = self.dob_at(r)[0]
        if i < 0:
            return None
        doy, y = struct.unpack_from("<HH", r, i)
        t = datetime.date(y, 1, 1) + datetime.timedelta(days=doy - 1)
        return (t.day, t.month, t.year)

    def languages(self, d):
        """[(language DBID, fluency)]: a count, then 9-byte entries of row index,
        language DBID and fluency (Baba 19/5 and 88/10, Cicero 21/2, Adrien Silva
        8/5 19/10 15/2 10/5, the user's probe player 24/4 66/5). The NATIVE
        language is not in it - the game works that out itself."""
        if d not in self.db.prows or self.world:
            return []                  # FM17's language entries are not decoded
        s, e = self.db.prows[d]
        r = self.db.people[s:e]
        for p in range(104, len(r) - 10):
            n = r[p]
            if not 1 <= n <= 8 or p + 1 + 9 * n > len(r):
                continue
            ents = []
            for k in range(n):
                q = p + 1 + 9 * k
                idx, lang = struct.unpack_from("<II", r, q)
                if not (0 < lang < 400 and idx < lang <= idx + 4 and 1 <= r[q + 8] <= 20):
                    break
                ents.append((lang, r[q + 8]))
            if len(ents) == n:
                return ents
        return []

    def profile_ops(self, uid, d, props, rng, full=False):
        """Height and home-grown status from this database, where the file says
        nothing. Written after the type change, which clears home-grown status."""
        import repair_type_change as rtc
        ops, done = [], []
        h = self.height(d)
        if h and "Phes" not in props:
            ops.append(build.int_op(uid, "Phes", h, rng, odvl=0))
            done.append("height %d" % h)
        clubs, nations = self.home_grown(d)
        if clubs and "Phgc" not in props:
            ops += rtc.hg_ops(str(uid), "Phgc", rtc.HG_CLUB_COL, "Cclu", clubs, build.BUILD, rng)
        if nations and "Phgn" not in props:
            ops += rtc.hg_ops(str(uid), "Phgn", rtc.HG_NATION_COL, "Nnat", nations, build.BUILD, rng)
        if clubs or nations:
            done.append("home-grown %d club(s), %d nation(s)" % (len(clubs), len(nations)))
        if not full:
            return ops, done
        # a recreated person starts empty: everything a database record carries
        # by itself has to be written (user, 2026-11-13: Hugo Seco, Cicero, Baba)
        s, e = self.db.prows[d]
        bt = self.db.people[s + self.lay["body"]] if self.lay["body"] else 0
        if 1 <= bt <= 5 and "Pbdt" not in props:
            ops.append(build.int_op(uid, "Pbdt", bt, rng, odvl=0))
            done.append("body type")
        blk = self.birth_block(d)
        if blk:
            if blk["nation"] and "Pnti" not in props:
                ops.append(nrr.nation_op(uid, blk["nation"], rng))
                done.append("nationality")
            if blk["city"] and "Pcbi" not in props:
                ops.append(build.city_op(uid, blk["city"], rng))
                done.append("birth city")
            for p, v in blk["personality"].items():
                if v and p not in props:
                    ops.append(build.int_op(uid, p, v, rng, odvl=0))
            done.append("personality")
            # ethnicity and skin tone are stored as the editor's own codes (user's
            # probe and FM26 labels, 2026-11-13: Pepe 1 Mediterranean/Hispanic, Baba,
            # Cicero and Heldon 3 African/Caribbean; skin code 10 shows as "Skin
            # Tone 11"). Hair colour and length are NOT in this block - five
            # labelled players fit no byte - so they stay a hand fix.
            if 1 <= blk["Peth"] <= 10 and "Peth" not in props:
                ops.append(build.int_op(uid, "Peth", blk["Peth"], rng, odvl=0))
                done.append("ethnicity")
            if blk["Pskt"] and "Pskt" not in props:
                ops.append(build.int_op(uid, "Pskt", blk["Pskt"], rng, odvl=-1))
                done.append("skin tone")
        langs = self.languages(d)
        if langs and "PElg" not in props:
            ops += language_ops(uid, langs, rng)
            done.append("%d language(s)" % len(langs))
        return ops, done


class Ids:
    """Created ids from creator/ids.json, kept clear of FM26's AND FM27's people:
    `mint_id` only knew FM26, and a high word naming an FM27 person collides."""

    class _Both:
        def __init__(self, bufs):
            self.bufs = bufs

        def find(self, pat):
            return max(b.find(pat) for b in self.bufs)

    def __init__(self, fm26, fm27):
        self.dbs = self._Both([fm26.db.basic, fm27.db.basic])

    def mint(self, key):
        build.seed_id_ledger(IDS)
        used_hi, used_lo, data = build.load_id_ledger(IDS)
        by_key = data.setdefault("by_key", {})
        if key in by_key:
            return int(by_key[key])
        uid, = rlr.free_ids(1, used_hi, used_lo, self.dbs, random.Random(zlib.crc32(key.encode())))
        by_key[key] = str(uid)
        build.save_id_ledger(IDS, used_hi, used_lo, data, [str(uid)])
        return uid


def index_docs(dbids):
    """The FM name index's person documents - FM27's for anyone FM27 still has
    (checked 2026-11-13: its classification agrees with FM27 on 40 of 40 people
    whose type changed, with FM26 on none), a stale FM26 one for the dropped."""
    return nrr.people(dbids)


# --------------------------------------------------------------- the file ---

def dbid_of(uid):
    n = int(uid)
    return n // S if n and n % S == 0 else None


def norm_words(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    return {w for w in re.split(r"[\s\-]+", s) if len(w) > 2 and w not in ("dos", "das", "de", "da", "do")}


def fingerprint(rec):
    r = ET.fromstring(ET.tostring(rec))
    for tag in ('large[@id="db_unique_id"]', 'integer[@id="db_random_id"]', 'integer[@id="version"]'):
        e = r.find(tag)
        if e is not None:
            r.remove(e)
    return ET.tostring(r)


def date_of(rec):
    nv = rec.find('*[@id="new_value"]')
    if nv is not None and nv.tag == "date":
        return (int(nv.get("day")), int(nv.get("month")), int(nv.get("year")))
    return None


def plus_years(d, n):
    day, month, year = d
    if (day, month) == (29, 2):
        try:
            datetime.date(year + n, 2, 29)
        except ValueError:
            day = 28
    return (day, month, year + n)


# ------------------------------------------------------------------ ops ----

def attr_op(uid, prop, value, rng):
    """An attribute change in the shape the Legends files write it: a string."""
    return build.scalar_op(uid, prop, ET.Element("string", value=str(value)), rng,
                           ET.Element("string", value="0"))


def position_op(uid, prop, value, rng):
    return build.int_op(uid, prop, value, rng, odvl=0)


def club_ops(uid, club, join, rng):
    """His club, then Date Joined and Date Moved To Nation: setting a club resets
    Date Joined, so the dates have to come after it."""
    ops = [build.ref_op(uid, "Pcti", build.team_ref(club), "Ttea", rng)]
    if join:
        ops.append(build.date_op(uid, "Pcjd", join, rng))
        ops.append(build.date_op(uid, "PCNj", join, rng))
    return ops


# ---------------------------------------------------------------- legends ---

def decisions(country):
    """legends/<country>_decisions.json: the user's own verdicts. "remove": {uid: why}
    drops a record; "move": {"to": uid, "from": uid, "changes": [db_random_id, ...],
    "drop": [db_random_id, ...]} hands changes another person's edits landed on back
    to their owner, and "drop" removes single changes outright."""
    dp = os.path.join(ROOT, "legends", "%s_decisions.json" % country.lower())
    return json.load(open(dp, encoding="utf-8")) if os.path.exists(dp) else {}


def apply_moves(changes, moves):
    """Two people's edits on one record (Amorebieta's FM16-FM24 edits sitting on
    Zubizarreta's id, Spain - user, 2026-12-08): each listed change, found by its
    db_random_id on the "from" record, is retargeted to the "to" record; a change
    in "drop" is removed. Done before anything reads the file."""
    moved = dropped = 0
    for m in moves:
        to_, from_ = m["to"], m["from"]
        go, kill = set(m.get("changes", [])), set(m.get("drop", []))
        for rec in list(changes):
            u = rec.find('large[@id="db_unique_id"]')
            r = rec.find('integer[@id="db_random_id"]')
            if u is None or r is None or u.get("value") != from_:
                continue
            if r.get("value") in kill:
                changes.remove(rec)
                dropped += 1
            elif r.get("value") in go:
                u.set("value", to_)
                moved += 1
        if moved != len(go) or dropped != len(kill):
            raise SystemExit("decisions: moved %d of %d, dropped %d of %d changes from %s - "
                             "the list no longer matches the file" % (moved, len(go), dropped, len(kill), from_))
    return moved, dropped


def scan(path, moves=None):
    tree = ET.parse(path)
    changes = tree.getroot().find('list[@id="db_changes"]')
    if moves:
        apply_moves(changes, moves)
    created, recs = set(), defaultdict(list)
    for rec in changes:
        if c.rec_prop(rec) == "ADDR":
            for nv in rec.findall('record[@id="new_value"]'):
                u = nv.find('large[@id="db_unique_id"]')
                if u is not None:
                    created.add(u.get("value"))
        t = rec.find('integer[@id="database_table_type"]')
        if t is not None and t.get("value") == "1":
            recs[c.rec_uid(rec)].append(rec)
    return tree, changes, created, recs, c.detect_staff(changes), c.person_names(changes)


def makes_player(rs):
    return any(c.rec_prop(r) == "Ptyp" and r.find('*[@id="new_value"]') is not None
               and r.find('*[@id="new_value"]').get("value") == "2" for r in rs)


def is_legend(uid, rs, created):
    return uid in created or makes_player(rs) or any(c.rec_prop(r) == "Plhs" for r in rs)


def file_club(rs):
    """(club set by Pcti, club of the open spell, its join date)."""
    pcti = None
    for r in rs:
        if c.rec_prop(r) == "Pcti":
            ref = c.club_of(r.find('*[@id="new_value"]'))
            pcti = ref[1] if ref else None
    spells = c.replay_spells([r for r in rs if c.rec_prop(r) == "Pnph"])
    open_sp = next((sp for sp in reversed(spells) if sp["left"] is None and sp.get("team")), None)
    join = None
    j = open_sp.get("join") if open_sp else None
    if j is not None and getattr(j, "tag", None) == "date":
        dd = tuple(int(x) for x in c.dtup(j))
        if dd[2] not in (1900, 1901) and dd[2] >= 1000:
            join = dd
    return pcti, (open_sp["team"][1] if open_sp else None), join


def career_season(rs):
    plhs = [r for r in rs if c.rec_prop(r) == "Plhs"]
    return c.current_season(plhs, None, SEASON) if plhs else None


def twin_of(uid, rs, created, recs, names, dob_of):
    """A created record in the same file that already carries this lost person:
    a copy of his changes (rebuild_lost_records), or the same date of birth and a
    shared name word, or the same date of birth on an unnamed record."""
    mine = [fingerprint(r) for r in rs]
    best, share = None, 0.0
    if mine:
        for cu in created:
            if cu not in _FP:
                _FP[cu] = {fingerprint(r) for r in recs.get(cu, [])}
            n = sum(1 for f in mine if f in _FP[cu])
            if n / len(mine) > share:
                best, share = cu, n / len(mine)
    if share >= 0.3:
        return best, "his changes were copied onto created record %s in FM26" % best
    d = dob_of.get(uid)
    if d:
        for cu in created:
            if dob_of.get(cu) == d:
                nm = names.get(cu)
                if not nm or (norm_words(nm) & norm_words(_NAME.get(uid, ""))):
                    return cu, "already recreated in FM26 as %s (%s)" % (nm or "unnamed", cu)
        # the same BIRTHDAY (the year is relabelled edition after edition) and
        # the created record's full name among the index's names for him: Beto
        # (13345, born 3/5/2010) is the created "Roberto Luis Gaspar Deus Severo"
        # (3/5/2009), and the short name "Beto" alone shares no word with it
        terms = [norm_words(t) for t in _TERMS.get(uid, [])]
        for cu in created:
            cd = dob_of.get(cu)
            nm = names.get(cu)
            if cd and nm and cd[:2] == d[:2] and abs(cd[2] - d[2]) <= 3:
                w = norm_words(nm)
                if any(len(w & t) >= 2 for t in terms):
                    return cu, "already recreated in FM26 as %s (%s)" % (nm, cu)
    return None, None


_FP, _NAME, _TERMS = {}, {}, {}

GENERIC_CLUB = {"sport", "clube", "club", "futebol", "football", "fc", "sad", "de", "do", "da", "dos",
                "das", "e", "desportivo", "cf", "sc", "cd", "sporting", "grupo", "associacao", "uniao"}


def club_words(namer, cid):
    """The distinctive words of a club's name: Estrela da Amadora and Club Football
    Estrela da Amadora SAD share "estrela" and "amadora" - one club in two
    database records (user, 2026-11-14: Chainho, Miguel)."""
    if not cid:
        return set()
    e = namer.entry("team", cid) or {}
    return {w for w in norm_words(e.get("n") or "") if w not in GENERIC_CLUB and len(w) > 3}


def created_twin(uid, rs, cands, names, dob_of, namer):
    """A legend created in the file that is this real record under another id:
    the same birthday, a shared name word, and the same club (or a club that is
    the same club in another database record) or a birth year within 3. Catches
    Carlos Chainho (real 522, FM16 changes; created in FM26 at Estrela SAD, born a
    year apart) and Miguel (lost 7003451; the created Miguel Monteiro, 8 years
    apart - the birth year is relabelled edition after edition)."""
    d = dob_of.get(uid)
    if not d:
        return None
    mine = norm_words(_NAME.get(uid, "") + " " + (names.get(uid) or ""))
    for t in _TERMS.get(uid, []):
        mine |= norm_words(t)
    pc, sp, _ = file_club(rs)
    myclub = club_words(namer, pc or sp)
    for cu, crs in cands:
        cd = dob_of.get(cu)
        if cu == uid or not cd or cd[:2] != d[:2]:
            continue
        theirs = [w for w in re.split(r"[\s\-]+", unicodedata.normalize("NFKD", names.get(cu) or "")
                  .encode("ascii", "ignore").decode().lower()) if len(w) > 2]
        short = norm_words(_NAME.get(uid, "") or names.get(uid) or "")
        # the shared word must be his surname, or his whole one-word name ("Miguel",
        # "Costinha"): a first name alone pairs Chiquinho Conde with Francisco
        # Crisanto, who merely shares his birthday and club
        # any of his surnames counts, not only the last (Ivan Helguera Borja is the
        # real Ivan Helguera - user, 2026-12-09); the birthday check above stays
        if not theirs or not ((set(theirs[1:] or theirs) & mine) or (len(short) == 1 and short <= set(theirs))):
            continue
        cpc, csp, _ = file_club(crs)
        # the same club is required: a birthday and a common name word alone pair
        # strangers among 1800 legends (Paulo Assuncao "da Silva" with Eusebio)
        if myclub & club_words(namer, cpc or csp):
            return cu
    return None


# Negative PA codes and the middle of the range each stands for (user, 2026-11-13:
# a young player with a fixed PA gets the code whose middle is closest to PA - 5;
# Heldon 130 -> 125 -> -7)
NEG_PA = [(-10, 185), (-95, 175), (-9, 165), (-85, 155), (-8, 145), (-75, 135), (-7, 125),
          (-65, 115), (-6, 105), (-55, 95), (-5, 85), (-45, 75), (-4, 65), (-35, 55), (-3, 45),
          (-25, 35), (-2, 25), (-15, 17), (-1, 10)]
YOUNG_FROM = 2005                    # 21 or younger at the end of 2026


def under_21(born):
    """Under 21 on 1 July 2026, the season's first day: the only legends whose PA is a
    negative code (user, 2026-12-21: the rule had taken every legend born in 2005 or
    later, Pele and Ronaldo -10, George Best -95). born = (day, month, year)."""
    return bool(born) and (born[2], born[1], born[0]) > (2005, 7, 1)
OLD_PROFILE_BEFORE = 3569            # attributes last written before FM24: redo by hand


def negative_pa(pa):
    return min(NEG_PA, key=lambda cm: (abs(cm[1] - (pa - 5)), cm[0]))[0]


STAFF_ONLY = ("ND", "Ncra", "Npta", "Ncrr", "Nwrr", "Nhmr")


def players_typed_as_staff(changes, staff):
    """Ids the converter's staff test caught for an N change a player can carry too
    (NEUI, Npaf/Npdf/Npsf), while the record holds a player's attributes (20 or more)
    and no staff ability, reputation or attribute: they are players (user,
    2026-12-12: Alexis Sanchez, Dzeko, Vidal, Douglas Costa, Daniel Bravo, Ingesson,
    Simplicio)."""
    pd, staffish = defaultdict(set), set()
    for rec in changes:
        u, p = c.rec_uid(rec), c.rec_prop(rec)
        if u not in staff:
            continue
        if p in ATTRIBUTES:
            pd[u].add(p)
        if p.startswith(STAFF_ONLY):
            staffish.add(u)
    return {u for u, ps in pd.items() if len(ps) >= 20 and u not in staffish}


def last_int(rs, prop):
    v = None
    for r in rs:
        if c.rec_prop(r) == prop:
            nv = r.find('*[@id="new_value"]')
            if nv is not None and (nv.get("value") or "").lstrip("-").isdigit():
                v = int(nv.get("value"))
    return v


def last_date(rs, prop):
    d = None
    for r in rs:
        if c.rec_prop(r) == prop:
            nv = r.find('*[@id="new_value"]')
            if nv is not None and nv.tag == "date":
                d = date_of(r)
            elif nv is not None and nv.tag == "null":
                d = None
    return d


REPS = ("PCRP", "PHRP", "PWRP")


def reputation_ops(uid, rs, props, rng, obs):
    """A recreated or ex-staff player has no reputation of his own: the empty
    ones are filled from his CA - current and home reputation = CA, world = CA - 45
    (user, 2026-11-13: Edgar Costa)."""
    ca = last_int(rs, "PCAB")
    if not ca or ca <= 0:
        return []
    want = {"PCRP": ca, "PHRP": ca, "PWRP": max(0, ca - 45)}
    ops = [build.int_op(uid, p, v, rng, odvl=0) for p, v in want.items() if p not in props]
    if ops:
        obs.append("reputations from CA %d" % ca)
    return ops


def contract_sync_ops(uid, career, rs, rng, obs, count):
    """Date Joined (`Pcjd` and `PCNj`, both forced - CLAUDE.md 5e) put on the join
    of the club spell the rewritten career leaves open, where the file says
    otherwise; a contract signed before that day is moved to it."""
    spells = c.replay_spells([o for o in career if c.rec_prop(o) == "Pnph"])
    open_ = [sp for sp in spells if sp["left"] is None and sp["join"] is not None]
    if not open_:
        return []
    j = open_[-1]["join"]
    join = (int(j.get("day")), int(j.get("month")), int(j.get("year")))
    if join[2] in (0, 1900):
        return []
    ops = []
    for p in ("Pcjd", "PCNj"):
        if last_date(rs, p) != join:
            ops.append(build.date_op(uid, p, join, rng))
    signed = last_date(rs, "Pcsd")
    if signed and (signed[2], signed[1], signed[0]) < (join[2], join[1], join[0]):
        ops.append(build.date_op(uid, "Pcsd", join, rng))
    if ops:
        obs.append("contract joined date set to %d/%d/%d, the career's open spell" % join)
        count["contract dates synced"] += 1
    return ops


def last_dob(rs):
    d = None
    for r in rs:
        if c.rec_prop(r) == "Pdob" and date_of(r):
            d = date_of(r)
    return d


def player_block_ops(uid, block, props, rng):
    """Positions first - the 20s before the rest, so the editor never puts in its
    own default (it rates a new player 20 at centre back the moment any other
    position is set while none is at 20; user, 2026-11-13: Adrien Silva) - then
    the attributes. Only what the file does not state itself."""
    ops = []
    pos = sorted(((p, v) for p, v in block.items() if p in POSITIONS and p not in props),
                 key=lambda pv: -pv[1])
    for p, v in pos:
        ops.append(position_op(uid, p, v, rng))
    for p, v in block.items():
        if p in ATTRIBUTES and p not in props:
            ops.append(attr_op(uid, p, v, rng))
    return ops


# ------------------------------------------------- careers off the database ---
# A real legend the converter's rebuild refuses is one of three things, told
# apart by his own playing-history ops (2026-11-13, Portugal's 65):
#   authored    a Clear, or a whole-grid write (a list of rows, the FM26 editor's
#               bulk add), and nothing after it cites the database: the career is
#               the file's own and is right once shifted (Gelson Martins' youth
#               row; Hugo Seco's lone Clear is a 16-year-old with no seasons yet)
#   db edits    FM26 edits on FM26's own rows, no Clear (Alejandro Marques'
#               deletes): replayed on FM26's rows - what the user saw in FM26 -
#               moved +1, Cleared and rewritten, so FM27's rows cannot miss them
#   lost        gone from FM26 too, so the edits fail everywhere (Carlos
#               Secretario): FM24's rows moved by the years his date of birth
#               sits after FM24's own, the rule every career follows (CLAUDE.md 3),
#               seasons after the base season dropped.

def ref_el(key, dbid, tag="value"):
    """A club (Ttea) or division (competition) reference on a database id."""
    import xml.etree.ElementTree as ET
    el = ET.Element("record", id=tag)
    ET.SubElement(el, "large", id=key, value=str(int(dbid) * S))
    ET.SubElement(el, "integer", id="DBID", value=str(dbid))
    return el


def _date_el(t, fid):
    import xml.etree.ElementTree as ET
    return ET.Element("date", id=fid, day=str(t[0]), month=str(t[1]), year=str(t[2]), time="0")


def db_rows(hrows):
    """A release database's playing history as rebuild rows."""
    import clean_import as ci
    import xml.etree.ElementTree as ET
    out = []
    for h in hrows:
        r = ci.blank_row()
        r.update(year=h["year"], yror=h["yror"] or 0, apps=h["apps"], gols=h["gols"],
                 ytht=bool(h["ytht"]), onln=bool(h["onln"]))
        if h["cash"] is not None and h["cash"] > 0:
            r["cash"] = ET.Element("integer", id="value", value=str(h["cash"]))
        if h["club"]:
            r["club"] = ref_el("Ttea", h["club"])
        if h["divi"]:
            r["divi"] = ref_el("competition", h["divi"])
        for f in ("join", "leaving"):
            if h[f]:
                r[f] = _date_el(h[f], f)
        out.append(r)
    return out


def _list_rows(nv):
    """The rows of a whole-grid write."""
    import clean_import as ci
    out = []
    for row in nv:
        r = ci.blank_row()
        y = row.find('integer[@id="year"]')
        r["year"] = int(y.get("value")) if y is not None else 1900
        yr = row.find('integer[@id="yror"]')
        r["yror"] = int(yr.get("value")) if yr is not None else 0
        for f in ("apps", "gols"):
            e = row.find('*[@id="%s"]' % f)
            r[f] = None if e is None or e.tag == "null" else int(e.get("value"))
        for f in ("ytht", "onln"):
            e = row.find('boolean[@id="%s"]' % f)
            r[f] = e is not None and e.get("value") == "true"
        e = row.find('*[@id="cash"]')
        r["cash"] = copy.deepcopy(e) if e is not None and e.tag != "null" else None
        for src, dst in (("column_id", "club"), ("team", "club"), ("divi", "divi")):
            e = row.find('record[@id="%s"]' % src)
            if e is not None:
                v = copy.deepcopy(e)
                v.set("id", "value")
                r[dst] = v
        for f in ("join", "leaving"):
            e = row.find('date[@id="%s"]' % f)
            if e is not None and int(e.get("year")) not in (0, 1900):
                r[f] = copy.deepcopy(e)
        out.append(r)
    return out


# What the FM24 -> FM26 converter wrote under the FM24 build itself: its career and
# spell rebuilds and the contract dates it appends to every record. A record whose
# only FM24-build changes are these was never edited in FM24 (2026-12-09: Cheryshev,
# FM18 profile, held as "FM24" for two contract dates).
CONVERTER_STAMPED = {"Plhs", "Pnph", "PPsT", "Pcjd", "PCNj", "Pcsd", "Pcex"}


# Portuguese names the squad sheets use for a nationality, folded -> FM's name, folded
# a squad sheet writes a nation as a FIFA-style three-letter code or by its
# Portuguese name (user, 2026-12-10); codes and names FM's own search terms do
# not carry, mapped to FM's English name (a code that could be two nations -
# MAL, MON, BUR, CAM, MAU, SLO - is left out and never blocks a match)
SHEET_NATIONS = {
    "rom": "romania", "swi": "switzerland", "cav": "cape verde", "cbv": "cape verde", "lat": "latvia",
    "tog": "togo", "tto": "trinidad & tobago", "mad": "madagascar", "mdg": "madagascar", "cur": "curacao",
    "els": "el salvador", "tuk": "turkmenistan", "gua": "guatemala", "lyb": "libya", "lbr": "liberia",
    "ple": "palestine", "cha": "chad", "syr": "syria", "tpe": "chinese taipei", "lbn": "lebanon",
    "leb": "lebanon", "pri": "puerto rico", "tah": "tahiti", "jap": "japan", "taj": "tajikistan",
    "tan": "tanzania", "ssd": "south sudan", "ber": "bermuda", "gra": "grenada", "pak": "pakistan",
    "pais basco": "spain", "sao marino": "san marino", "libia": "libya", "liberia": "liberia",
    "iraque": "iraq", "togo": "togo", "zimbabue": "zimbabwe", "guine equatorial": "equatorial guinea",
    "guine": "guinea", "egipto": "egypt", "benim": "benin", "serra leoa": "sierra leone",
    "sierra leoa": "sierra leone", "ilhas faroe": "faroe islands", "coreia do norte": "north korea",
    "cazaquistao": "kazakhstan", "luxemburgo": "luxembourg", "rep do congo": "congo", "gabao": "gabon",
    "moldavia": "moldova", "irao": "iran", "bosnia herzegovina": "bosnia and herzegovina",
    "bosnia": "bosnia and herzegovina", "bielorrussia": "belarus", "trinidad e tobago": "trinidad & tobago",
    "trinidade e tobago": "trinidad & tobago", "madagascar": "madagascar", "macedonia do norte": "north macedonia",
    "macedonia": "north macedonia", "chipre": "cyprus", "lituania": "lithuania", "letonia": "latvia",
    "burquina faso": "burkina faso", "guatemala": "guatemala", "rep checa": "czech republic",
    "chequia": "czech republic", "comores": "comoros", "filipinas": "philippines",
    "rep dominicana": "dominican republic", "rep irlanda": "republic of ireland", "azerbaijao": "azerbaijan",
    "quenia": "kenya", "sudao": "sudan", "afeganistao": "afghanistan", "r d congo": "dr congo",
    "rd congo": "dr congo", "arabia saudita": "saudi arabia", "iemen": "yemen", "jordania": "jordan",
    "senegala": "senegal", "guadalupe": "guadeloupe", "s tome & principe": "sao tome e principe",
}
PT_NATIONS = {
    "brasil": "brazil", "espanha": "spain", "italia": "italy", "inglaterra": "england",
    "alemanha": "germany", "franca": "france", "holanda": "netherlands", "paises baixos": "netherlands",
    "escocia": "scotland", "belgica": "belgium", "suecia": "sweden", "suica": "switzerland",
    "dinamarca": "denmark", "noruega": "norway", "russia": "russia", "croacia": "croatia",
    "servia": "serbia", "grecia": "greece", "turquia": "turkey", "polonia": "poland", "japao": "japan",
    "estados unidos": "usa", "mexico": "mexico", "uruguai": "uruguay", "paraguai": "paraguay",
    "colombia": "colombia", "nigeria": "nigeria", "gana": "ghana", "camaroes": "cameroon",
    "marrocos": "morocco", "argelia": "algeria", "costa do marfim": "ivory coast", "cabo verde": "cape verde",
    "mocambique": "mozambique", "guine-bissau": "guinea-bissau", "republica checa": "czech republic",
    "hungria": "hungary", "romenia": "romania", "ucrania": "ukraine", "irlanda": "republic of ireland",
    "pais de gales": "wales", "egito": "egypt", "tunisia": "tunisia", "eslovaquia": "slovakia",
    "eslovenia": "slovenia", "equador": "ecuador", "africa do sul": "south africa", "coreia do sul": "korea republic",
    "irlanda do norte": "northern ireland", "finlandia": "finland", "islandia": "iceland", "austria": "austria",
}


def edited_in_fm24(ws):
    for r in ws:
        b = c.rec_build(r) or 0
        if b >= M.PROTECTED_FROM or (b >= M.FM24 and c.rec_prop(r) not in CONVERTER_STAMPED):
            return True
    return False


def is_authored(plhs):
    """Does a Clear or a whole-grid write start what the file says about him?"""
    for r in plhs:
        nv = r.find('*[@id="new_value"]')
        if nv is not None and (nv.tag == "list" or c.parse_op(r)[0] == "3"):
            return True
    return False


def replay_on(rows, ops):
    """Replay playing-history ops the way the editor does - each op on the FIRST
    row its snapshot fits, a miss dropped - starting from the given rows."""
    import clean_import as ci
    inv = {v: k for k, v in ci.COL.items()}
    rows = [dict(r) for r in rows]
    for rec in ops:
        nv = rec.find('*[@id="new_value"]')
        if nv is None:
            continue
        if nv.tag == "list":
            rows = _list_rows(nv)
            continue
        lsop, col, val, st = c.parse_op(rec)
        if lsop == "3":
            rows = []
            continue
        if lsop == "0":
            rows.append(ci.new_row())
            continue
        hit = next((r for r in rows if st is not None and ci.snap_matches(r, st)), None)
        if hit is None:
            continue
        if lsop == "2":
            rows.remove(hit)
        elif lsop == "4":
            rows.insert(rows.index(hit) + 1, dict(hit))
        elif lsop == "1" and col in inv:
            k = inv[col]
            if k in ("year", "yror"):
                hit[k] = int(val.get("value")) if val is not None and val.get("value") else (1900 if k == "year" else 0)
            elif k in ("apps", "gols"):
                hit[k] = None if val is None or val.tag == "null" or not val.get("value") else int(val.get("value"))
            elif k in ("ytht", "onln"):
                hit[k] = val is not None and val.get("value") == "true"
            elif k in ("join", "leaving"):
                hit[k] = None if val is None or val.tag != "date" or int(val.get("year")) in (0, 1900) \
                    else copy.deepcopy(val)
            else:                       # club, division, fee
                hit[k] = None if val is None or val.tag == "null" else copy.deepcopy(val)
    return [r for r in rows if r["year"] not in (0, 1900)]


def career_ops(uid, rows, namer):
    """Clear and write a career, then the club spells derived from it."""
    import clean_import as ci
    rows = sorted(rows, key=lambda r: (r["year"], r["yror"]))
    ops = ci.emit_rows(str(uid), rows, build.BUILD)
    sp = c.spells_from_career(rows, [], 0, 0, namer, seasons=c.Seasons(namer))
    if sp:
        ops += c.emit_spells(str(uid), sp, build.BUILD)
    return ops


def future_spell_fix(uid, ops, rs=(), namer=None):
    """A rebuilt career whose open club spell starts AFTER FM27's season opens
    (56 in Portugal). The base row of the club he leaves records 0 appearances,
    so the rebuild read it as a played season and placed the WHOLE career one
    year late - Luis Esteves' real 2012/13 is his 2022/23, not 2023/24 (user,
    2026-11-14, from his real career) - and the club he moves to opened on
    1/7/2027. Every row and spell date is moved back a year; the move itself
    lands on his own Date Joined where that falls in the base season (Amadou
    Dante, 1/9/2026), else 1/7/2026.

    In a calendar-year league the base year IS a season he plays before moving
    (Galeno: 10 games for Trindade, then Gremio Anapolis, then Porto in July), so
    there nothing moves but the last spell, and his rows at the club he leaves
    end on the day he goes. Returns (new ops, old join) or (None, None)."""
    import xml.etree.ElementTree as ET
    import clean_import as ci
    pnph = [o for o in ops if c.rec_prop(o) == "Pnph"]
    spells = c.replay_spells(pnph)
    if not spells:
        return None, None
    last = spells[-1]
    j = last["join"]
    if last["left"] is not None or j is None or int(j.get("year")) <= SEASON:
        return None, None
    tup = lambda v: (int(v.get("day")), int(v.get("month")), int(v.get("year")))
    old = tup(j)
    own = last_date(rs, "Pcjd")
    when = own if own and (SEASON, 7, 1) <= (own[2], own[1], own[0]) <= (SEASON + 1, 6, 30) else (1, 7, SEASON)
    new = ET.Element("date", id="value", day=str(when[0]), month=str(when[1]), year=str(when[2]), time="0")
    # the club he leaves: the spell that ended on the old date, not merely the
    # one listed before it - that can be a loan (Luis Esteves' Feirense)
    ended = [sp for sp in spells[:-1] if sp["left"] is not None and tup(sp["left"]) == old]
    prev = str(ended[-1]["team"][1]) if ended else None
    nat = c.Seasons(namer).nation(int(prev)) if prev and namer else None
    back = 0 if nat in c.CALENDAR_YEAR_NATIONS else 1

    def moved(v):
        if v is None:
            return None
        if tup(v) == old:
            return copy.deepcopy(new)              # a cell VALUE: id="value"
        v = copy.deepcopy(v)
        if back:
            c.shift_date_year(v, -back)
        return v

    out = []
    for sp in spells:
        # the key only: emit_spells copies the reference into its snapshots, and a
        # DBID inside a snapshot makes every later op on the row miss (Grobbelaar)
        d = {"ref": ci.club_el_from(("large", str(int(sp["team"][1]) * S))),
             "join": moved(sp["join"]), "left": moved(sp["left"])}
        if d["join"] is not None and d["left"] is not None and c.dtup(d["join"]) == c.dtup(d["left"]):
            continue                    # a spell squeezed to nothing
        out.append(d)
    rows = replay_on([], [o for o in ops if c.rec_prop(o) == "Plhs"])
    keep = []
    for r in rows:
        r = dict(r)
        for f in ("join", "leaving"):
            if r[f] is not None:
                r[f] = moved(r[f])
        r["year"] -= back
        if not back and r["year"] == SEASON and prev and ci.club_key(r) == prev:
            r["leaving"] = copy.deepcopy(new)
        keep.append(r)
    rest = [o for o in ops if c.rec_prop(o) not in ("Pnph", "Plhs")]
    return (rest + ci.emit_rows(str(uid), keep, build.BUILD)
            + c.emit_spells(str(uid), out, build.BUILD)), old


def behind(rows):
    """Seasons a written career falls short of FM27's base season: its last row
    is the base season when it records no figures, else the season before it.
    0 when it reaches 2026 or there is nothing to read."""
    if not rows:
        return 0
    top = max(r["year"] for r in rows)
    last = [r for r in rows if r["year"] == top]
    base = top if all(r["apps"] is None and r["gols"] is None for r in last) else top + 1
    return max(0, SEASON - base)


def shifted(rows, n, last=None):
    """Rows moved n years, dates with them; seasons after `last` dropped."""
    out = []
    for r in rows:
        if last is not None and r["year"] + n > last:
            continue
        r2 = dict(r)
        r2["year"] = r["year"] + n
        for f in ("join", "leaving"):
            if r[f] is not None:
                d = copy.deepcopy(r[f])
                c.shift_date_year(d, n)
                r2[f] = d
        out.append(r2)
    return out


def rebuild_real(fm26_file, out_dir, country):
    """The converter's real-record rebuild (CLAUDE.md 5e) run on the FM26 file,
    straight to FM27's season: the author's deletes and relabels read against the
    rows he saw, every kept row placed by his DOMINANT shift (Abel Ruiz: two rows
    relabelled to one season by a slip come out a season apart), then the club
    spells derived from that career. Returns {uid: (ops, shift)} for each real
    record it rebuilt, keyed by every id of the person."""
    out = os.path.join(out_dir, "fm27 rebuild - %s.xml" % country)
    r = c.convert(fm26_file, out, None, False, False, target_season=SEASON,
                  rebuild_real=True, namer=fm_names.Names())
    got = {}
    for p, v in r["real_rebuilt"].items():
        m = re.search(r"shift ([+-]\d+)", v[1])
        for u in r["members"][p]:
            # the shift is real years -> FM27 only where the rows were read off the
            # database; a career authored after a Clear is shifted from its own years
            real_based = "own Clear" not in v[1]
            got[u] = (v[0], int(m.group(1)) if m else None, real_based)
    return got


def sheet_clubs(country):
    """{player name: [(club id, youth)]} from the squad sheet extract in work/."""
    path = os.path.join(ROOT, "work", "%s_sheet_clubs.json" % country.lower())
    if not os.path.exists(path):
        return {}
    raw = json.load(open(path, encoding="utf-8"))
    cache = build._club_cache()
    out = {}
    for name, entries in raw.items():
        if name.startswith("_"):
            continue
        res = []
        for club, youth in entries:
            hit = build.resolve_club(club, country, cache)
            if hit:
                res.append((str(hit["id"]), youth))
        # two players can share a name once the captain marks are gone (Jorge
        # Vieira (C) at Sporting, Jorge Vieira at O Elvas): keep both
        out.setdefault(norm_name(name), [])
        out[norm_name(name)] += [e for e in res if e not in out[norm_name(name)]]
    build._club_cache_save(cache)
    return out


# a file's name -> the nation of its own clubs, where the two differ
def _other_files():
    """dbid -> the files that change him (legends/players_index.csv)."""
    out = defaultdict(set)
    p = os.path.join(ROOT, "legends", "players_index.csv")
    if os.path.exists(p):
        with open(p, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                if r["dbid"] and int(r["changes"] or 0) > 0:
                    out[r["dbid"]].add(r["file"])
    return out


OTHER_FILES = _other_files()


def fm26_stats(country, _cache={}):
    """{record id: (latest build, number of changes)} in a country's FM26 source
    file, cached in work/fm26_stats_<country>.json by mtime - which file owns a
    person edited in several (user, 2026-12-10)."""
    if country in _cache:
        return _cache[country]
    src = paths.fm26_file(country)
    cp = os.path.join(ROOT, "work", "fm26_stats_%s.json" % country.lower())
    got = {}
    if os.path.exists(src):
        mt = os.path.getmtime(src)
        if os.path.exists(cp) and json.load(open(cp, encoding="utf-8")).get("mtime") == mt:
            got = json.load(open(cp, encoding="utf-8"))["stats"]
        else:
            text = open(src, encoding="utf-8").read()
            for m in re.finditer(r'db_unique_id" value="(\d+)"\s*/>(.*?)</record>', text, re.S):
                v = re.search(r'id="version" value="(\d+)"', m.group(2))
                b, n = got.get(m.group(1), (0, 0))
                got[m.group(1)] = (max(b, int(v.group(1)) if v else 0), n + 1)
            json.dump({"mtime": mt, "stats": got}, open(cp, "w", encoding="utf-8"))
    got = {k: tuple(v) for k, v in got.items()}
    _cache[country] = got
    return got


def fm26_edited(country, _cache={}):
    """The record ids the user edited in FM26 (a change at build 3733 or later) in a
    country's FM26 source file, cached in work/fm26_edited_<country>.json by mtime."""
    if country in _cache:
        return _cache[country]
    src = paths.fm26_file(country)
    cp = os.path.join(ROOT, "work", "fm26_edited_%s.json" % country.lower())
    got = set()
    if os.path.exists(src):
        mt = os.path.getmtime(src)
        if os.path.exists(cp) and json.load(open(cp, encoding="utf-8")).get("mtime") == mt:
            got = set(json.load(open(cp, encoding="utf-8"))["uids"])
        else:
            text = open(src, encoding="utf-8").read()
            for m in re.finditer(r'db_unique_id" value="(\d+)"\s*/>(.*?)</record>', text, re.S):
                v = re.search(r'id="version" value="(\d+)"', m.group(2))
                if v and int(v.group(1)) >= M.PROTECTED_FROM:
                    got.add(m.group(1))
            json.dump({"mtime": mt, "uids": sorted(got)}, open(cp, "w", encoding="utf-8"))
    _cache[country] = got
    return got


def name_tier_full(a, b):
    """The same player by name: a full name the same once accents go, or the very
    same one-word name."""
    return (len(a.split()) >= 2 and M.name_tier(a, b) >= 3) or M.name_tier(a, b) == 4


FILE_NATION = {"Czech": "Czech Republic", "USA": "United States", "China": "China PR"}

# squad sheet (Drive title) -> the nation its clubs belong to; the Avulsos sheets
# cover many nations and are matched on the club name alone
# each file's own squad sheet (user, 2026-12-11: a legend his OWN country's sheet
# lists at another club goes there - Van der Sar, Juventus in the file, Ajax in the
# Dutch sheet - instead of being dropped as "moved to a senior team")
OWN_SHEET = {"Portugal": "Portugal", "Spain": "Espanha", "Italy": "Itália", "England": "Inglaterra",
             "Germany": "Alemanha", "France": "França", "Netherlands": "Países Baixos", "Russia": "Rússia",
             "Brazil": "Brasil", "Turkey": "Turquia", "Greece": "Grécia", "Denmark": "Dinamarca",
             "Austria": "Áustria", "Belgium": "Bélgica", "Ukraine": "Ucrânia", "Norway": "Noruega",
             "Romania": "Roménia", "Hungary": "Hungria", "Serbia": "Sérvia", "Scotland": "Escócia",
             "Sweden": "Suécia", "Switzerland": "Suíça", "Croatia": "Croácia", "Czech": "Chéquia",
             "Argentina": "Argentina", "Poland": "Polónia", "Slovakia": "Eslováquia", "Bulgaria": "Bulgária",
             "China": "China", "Mexico": "México", "USA": "Estados Unidos da América", "Japan": "Japão"}
SHEET_NATION = {"Alemanha": "Germany", "Argentina": "Argentina", "Brasil": "Brazil", "Bulgária": "Bulgaria",
                "Bélgica": "Belgium", "China": "China PR", "Chéquia": "Czech Republic", "Croácia": "Croatia",
                "Dinamarca": "Denmark", "Escócia": "Scotland", "Eslováquia": "Slovakia", "Espanha": "Spain",
                "Estados Unidos da América": "United States", "França": "France", "Grécia": "Greece",
                "Hungria": "Hungary", "Inglaterra": "England", "Itália": "Italy", "Japão": "Japan",
                "México": "Mexico", "Noruega": "Norway", "Países Baixos": "Netherlands", "Polónia": "Poland",
                "Portugal": "Portugal", "Roménia": "Romania", "Rússia": "Russia", "Suécia": "Sweden",
                "Suíça": "Switzerland", "Sérvia": "Serbia", "Turquia": "Turkey", "Ucrânia": "Ukraine",
                "Áustria": "Austria"}


def norm_name(s):
    """Lower-case, no accents, no captain marks or seasons in brackets, no quotes:
    the squad sheet writes Jorge Vieira (C), Pedro "Pote" Goncalves."""
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode().lower()
    s = re.sub(r"\([^)]*\)", " ", s).replace('"', " ").replace("'", " ")
    return " ".join(s.split())


def shown_name(rs, fallback, db=None):
    """The name the game shows: common name, else first + second, never the full one
    (user, 2026-12-17: Ronaldinho's row read Ronaldo de Assis Moreira). db: the names
    FM holds for a real record, under the ones the file changes - the file often
    changes one half alone (Steve Bould's first name)."""
    got = dict(db or {})
    for r in rs:
        e, p = r.find('*[@id="new_value"]'), c.rec_prop(r)
        if p in ("Pcna", "Pfna", "Psna", "Pfln") and e is not None:
            got[p] = (e.get("value") or "").strip()
    return M.rule_name(got, fallback)


def lost_names(props, books, doc=None):
    """{property: name} a legend recreated as a new record must be given: his first and
    second name come from FM's own record, which he no longer has, and the file often
    changes the full name alone, or one half (Terry Butcher, Milan Baros - user,
    2026-12-24). props: what the file writes. books: Edition.names() of each release,
    newest first; else the name index's own name."""
    out = {}
    for got in list(books) + [dict(zip(("Pfna", "Psna"), ((doc or {}).get("name") or "").split(" ", 1)))]:
        for p in ("Pfna", "Psna"):
            if p not in props and p not in out and got.get(p):
                out[p] = got[p]
    return out


def short_club_name(entry):
    """FM's short name for a club, from its name-index entry (n: full name, t: search
    terms): a term whose every word starts a word of the full name ("Estrela Amadora",
    "Vit. Setubal"), each word whole or cut with a dot. The index also holds bare
    prefixes, which are not names ("Anorth" for Anorthosis, "Prish"): 2026-12-18."""
    import unicodedata

    def w(x):
        x = unicodedata.normalize("NFKD", x).encode("ascii", "ignore").decode().lower()
        return [t for t in x.replace(".", " ").split() if t]
    name = entry.get("n") or ""
    full = w(name)
    # a name made only of generic words is not the club: "City" is not Leicester
    # City, "Town" not Huddersfield Town, "Liga" not Liga Deportiva Alajuelense
    # (2026-12-18). Any word of its own will do ("Blooming", "Sundowns").
    short = [t for t in (entry.get("t") or []) if t and t[0].isupper() and not t.isupper()
             and t != name and w(t) and all(any(f.startswith(x) for f in full) for x in w(t))
             and all(p.endswith(".") or (w(p) and all(x in full for x in w(p))) for p in t.split())
             and any(x not in CLUB_WORDS and not x.isdigit() for x in w(t))]
    return min(short, key=len) if short else name


# words a club name shares with many others, never a club's own name on their own
CLUB_WORDS = {
    "a", "ac", "ad", "afc", "as", "asd", "athletic", "atletico", "atlético", "association", "associacao",
    "associazione", "atletica", "calcio", "cd", "cf", "city", "club", "clube", "club", "county", "csd",
    "cs", "de", "del", "della", "des", "deportivo", "desportivo", "di", "do", "da", "dos", "du", "e", "el",
    "f", "fc", "fk", "football", "futbol", "futebol", "fussballclub", "i", "il", "la", "le", "liga", "los",
    "real", "rovers", "s", "sad", "sc", "sd", "sociedade", "societa", "sport", "sporting", "sportiva",
    "sportclub", "ss", "sv", "the", "town", "uniao", "union", "unione", "united", "us", "wanderers",
    "albion", "athletico", "f.c.", "spa", "srl", "sa", "ud", "cp", "ca", "ec", "se", "ge", "aa",
    "deportiva", "desportiva", "sociedad", "asociacion", "recreativo", "recreativa", "esporte", "esportiva",
    "west", "east", "north", "south", "central", "inter", "dynamo", "dinamo", "futboll", "klub", "social",
    "cultural", "y", "profesional", "civil", "grupo", "desportos", "sportif", "sportive", "nk", "fk", "sk",
}


def teams_tab_clubs(path=None):
    """{club DBID: (team, country)} from the Comparativo's own Teams tab, as
    comparativo/fm_ids.json maps it ("Team|Country" -> DBID). The names the sheet's
    authors use, and the club's country for the League column. An id two names
    claim is left out (America-RJ / America-RN): 2026-12-18."""
    import collections
    path = path or os.path.join(ROOT, "comparativo", "fm_ids.json")
    names = collections.defaultdict(list)
    for key, d in json.load(open(path, encoding="utf-8")).items():
        if str(d).isdigit() and "|" in key:
            team, country = key.rsplit("|", 1)
            names[int(d)].append((team, country))
    return {d: v[0] for d, v in names.items() if len(v) == 1}


def competition_nations(careers, nation_of_competition):
    """{club DBID: nation} for clubs FM gives no nation, from the competitions on
    the career rows at that club: a Skonto season names the Latvian league. careers:
    (club DBID, competition DBID) pairs; the majority nation wins, a tie names none -
    the converter's own reading of an extinct club (EXTINCT_FROM_COMPETITION)."""
    import collections
    votes = collections.defaultdict(collections.Counter)
    for club, comp in careers:
        na = nation_of_competition(comp) if comp else None
        if club and na:
            votes[club][na] += 1
    out = {}
    for club, v in votes.items():
        top = v.most_common(2)
        if len(top) == 1 or top[0][1] > top[1][1]:
            out[club] = top[0][0]
    return out


NO_NATION = 0xFFFFFFFF


def vote_nations(idx, nation_of):
    """{club: nation} from {club: nation row} and the nations the index knows. Row
    ffffffff is "no nation", shared by every extinct club: voting on it named Skonto,
    Khimki and Pasching "Portugal" (2026-12-18), so it names nobody."""
    import collections
    votes = collections.defaultdict(collections.Counter)
    for d, i in idx.items():
        na = nation_of(d)
        if na and i != NO_NATION:
            votes[i][na] += 1
    names = {i: v.most_common(1)[0][0] for i, v in votes.items()}
    return {d: names.get(i, "") for d, i in idx.items()}


def name_parts(rs):
    """(full names, short names) the file gives him: Pfln; Pcna and first + second."""
    got = {}
    for r in rs:
        pr = c.rec_prop(r)
        if pr in ("Pfna", "Psna", "Pcna", "Pfln"):
            nv = r.find('*[@id="new_value"]')
            if nv is not None and nv.get("value"):
                got[pr] = nv.get("value")
    short = [got["Pcna"]] if "Pcna" in got else []
    if "Pfna" in got or "Psna" in got:
        short.append(" ".join(got[k] for k in ("Pfna", "Psna") if k in got))
    return ([got["Pfln"]] if "Pfln" in got else []), short


def as_dbid(x):
    x = int(x)
    return x // S if x >= S else x


# one club under two ids that share no name (user, 2026-11-15: AVS Futebol SAD is
# Desportivo das Aves - Jose Mota's Staff tab row)
CLUB_ALIASES = {frozenset(x[:2]) for x in json.load(open(os.path.join(ROOT, "legends", "club_aliases.json"),
                                                       encoding="utf-8")) if isinstance(x, list)}


def club_family(a, b, namer):
    """One club under two ids: the old Estrela da Amadora and Estrela da Amadora
    SAD, U. Leiria and UD Leiria - every distinctive word of one's names begins a
    word of the other's."""
    a, b = as_dbid(a), as_dbid(b)
    if a == b or frozenset((a, b)) in CLUB_ALIASES:
        return True
    if namer is None:
        return False
    namer.fetch([("team", a), ("team", b)])
    pools = []
    for x in (a, b):
        e = namer.entry("team", x) or {}
        # words of 4+ letters only: FC Porto's "FCP" begins Pacos de Ferreira's
        # "FCPF", and that made the two one club (Vitor at Pacos, 2026-11-15).
        # The OFFICIAL name only, never the search terms: nicknames and short
        # names are shared - Sporting's "Leoes" began Maritimo's "LeoesdaMadeira",
        # its "Sporting" is a word of SC Braga and Ceara Sporting Club, and every
        # one of those read as Sporting (2026-11-15)
        pools.append([ws for ws in ([w for w in club_key_words(n) if len(w) >= 4 and not w.startswith("#")]
                                    for n in [e.get("n")] if n) if ws])
    # a year in the name (Felgueiras 1932, Aves 1930) says nothing about which club
    flat = [{w for ws in p for w in ws if not w.isdigit()} for p in pools]
    if not all(flat):
        return False
    # FM's short official names keep an initial that is the whole difference:
    # A. Madrid and R. Madrid are both just "madrid" once it is dropped. Two
    # different initials are two clubs; one side without any is still the same
    # club (U. Leiria, FC Porto B) (2026-11-15)
    inits = []
    for x in (a, b):
        n = (namer.entry("team", x) or {}).get("n") or ""
        inits.append({w for w in norm_name(n.replace("-", " ")).replace(".", ". ").split()
                      if w.endswith(".") and len(w) <= 3})
    if inits[0] and inits[1] and inits[0] != inits[1]:
        return False
    # every word of each name begins a word of the other: FC Porto is not FC Porto
    # Lausanne, whose extra word the old one-way test let through (2026-11-15)
    return all(all(any(f.startswith(w) or w.startswith(f) for f in flat[1 - k]) for w in flat[k])
               for k in (0, 1))


def sheet_pick(by_sheet, full, short, career, now=None, namer=None, fit=None):
    """The squad sheet's club for a legend. His FULL name (status name, Pfln)
    found as is: the club his career passes through, else the only club that
    name has. A SHORT name (Pcna, first + second) or a sheet name whose every word
    is one of his ("Nogueira" for Antonio Jose Nogueira Santos): only at a club
    of his career - a short name is shared (Joao Pinto is two FC Porto/Benfica
    legends). fit(name key, club) rates the sheet row's position against his: 0
    never him (a goalkeeper row for an outfield player), 2 the position agrees, 1
    no telling. Among several rows of one name the best fit wins: the sheet has a
    Costinha at FC Porto (MDEF), Rio Ave (DD) and U. Leiria (GR), and all three
    clubs can be in each Costinha's career. Returns (club id, how matched) or None."""
    fk = [norm_name(n) for n in full if n]
    sk = [norm_name(n) for n in short if n]
    rate = (lambda k, cl: fit(k, cl)) if fit else (lambda k, cl: 1)

    def ents(keys):
        return [(cl, k) for k in keys for cl, _y in by_sheet.get(k, []) if rate(k, cl)]

    def best(pairs):
        pairs = [(cl, k) for cl, k in pairs if as_dbid(cl) in career]
        return max(pairs, key=lambda e: rate(e[1], e[0]))[0] if pairs else None
    if namer is not None:
        # a sheet club counts as his when it is one of his career clubs under
        # another id (club_family)
        sheet_ids = {as_dbid(cl) for cl, _k in ents(fk + sk)}
        career = set(career) | {x for x in sheet_ids if any(club_family(x, y, namer) for y in career)}
    exact = [cl for cl, _k in ents(fk)]
    hit = best(ents(fk))
    if hit:
        return hit, "squad sheet"
    # a full name alone, at a club he never played for, only when the name is long
    # enough to be his: two-word names collide (the sheet's Diogo Costa at Anadia,
    # Miguel Veloso at Olivais e Moscavide, Andre Silva at Arouca)
    if len(set(exact)) == 1 and any(len(k.split()) >= 3 for k in fk if by_sheet.get(k)):
        return exact[0], "squad sheet"
    # a two-word full name too, for a legend with no club at all in FM27 (Silvestre
    # Varela, Manuel Correia): there is no club of his for the sheet to contradict
    if len(set(exact)) == 1 and not now:
        return exact[0], "squad sheet, he has no club"
    hit = best(ents(sk))
    if hit:
        return hit, "squad sheet"
    mine = {w for k in fk + sk for w in k.split() if len(w) > 2}
    loose = []
    for k, ents_k in by_sheet.items():
        words = [w for w in k.split() if len(w) > 2]
        if words and set(words) <= mine:
            loose += [(cl, k) for cl, _y in ents_k if as_dbid(cl) in career and rate(k, cl)]
    top = max([rate(k, cl) for cl, k in loose] or [0])
    loose = list(dict.fromkeys(cl for cl, k in loose if rate(k, cl) == top))
    return (loose[0], "squad sheet, by surname and career") if len(loose) == 1 else None


PROP_SLOT = dict(zip(POSITIONS, ["GK", "D L", "D C", "D R", "DM", "M L", "M C", "M R",
                                 "AM L", "AM C", "AM R", "ST", "WB L", "WB R"]))
# the squad sheet's position codes, and the ones that mean staff (T coach, Pres.)
SHEET_SLOTS = {"gr": {"GK"}, "dc": {"D C"}, "dd": {"D R", "WB R"}, "de": {"D L", "WB L"},
               "mdef": {"DM", "M C"}, "mc": {"M C", "DM"}, "mac": {"AM C", "M C"},
               "ed": {"M R", "AM R", "WB R"}, "ee": {"M L", "AM L", "WB L"}, "pl": {"ST"},
               "mad": {"M R", "AM R"}, "mae": {"M L", "AM L"}, "md": {"M R"}, "me": {"M L"}}
SHEET_STAFF = {"t", "pres", "ta", "tgr", "tf", "dir", "dt", "presidente", "treinador"}
FILLER = {"de", "da", "do", "dos", "das", "e"}


CLUB_GENERIC = {"sport", "sp", "clube", "club", "futebol", "football", "fc", "sad", "de", "do", "da", "dos",
                "e", "desportivo", "desp", "cf", "sc", "cd", "ud", "ad", "gd", "sl", "ac", "uniao"}


def club_key_words(name):
    return [w for w in norm_name((name or "").replace(".", " ").replace("-", " ")).split()
            if len(w) > 1 and w not in CLUB_GENERIC]


def sheet_squads(country):
    """[(club as the sheet names it, its DBID or None, [(position, name, nation,
    youth)])] from work/<country>_sheet_squads.json."""
    path = os.path.join(ROOT, "work", "%s_sheet_squads.json" % country.lower())
    if not os.path.exists(path):
        return []
    cache = build._club_cache()
    out = []
    for club, rows in json.load(open(path, encoding="utf-8")).items():
        hit = build.resolve_club(club, country, cache)
        out.append((club, as_dbid(hit["id"]) if hit else None, [tuple(x) for x in rows]))
    build._club_cache_save(cache)
    return out


def squad_of(squads, cid, namer, country):
    """Every sheet row at club cid: the sheet writes one club several ways (U.
    Leiria and UD Leiria, Sp. Espinho and SC Espinho, Estrela Amadora) and they
    do not all resolve to the same id, so a sheet club also counts when every
    distinctive word of its name begins a word of the club's FM names. None when
    the sheet does not list the club at all."""
    e = namer.entry("team", cid) or {}
    if (e.get("na") or namer.nation(cid) or "") != country:
        return None                     # a foreign club: the sheet lists this country's
    pool = {w for n in [e.get("n")] + list(e.get("t") or []) for w in club_key_words(n)}
    rows, hit = [], False
    for club, did, rs in squads:
        kw = club_key_words(club)
        if did == cid or (kw and pool and all(any(p.startswith(w) for p in pool) for w in kw)):
            hit = True
            rows += [r for r in rs if r not in rows]
    return rows if hit else None


def sheet_slots(code):
    """(positions, is staff) of a squad sheet position code such as 'MAC (PL)'."""
    toks = [t for t in re.split(r"[/\s,.]+", norm_name((code or "").replace("(", "/").replace(")", ""))) if t]
    slots = set().union(*[SHEET_SLOTS.get(t, set()) for t in toks]) if toks else set()
    return slots, bool(toks) and not slots and all(t in SHEET_STAFF for t in toks)


def _w(n):
    return [w for w in norm_name(n).split() if len(w) > 1 and w not in FILLER]


def _near(a, b):
    """Same word, or one edit apart for words of five letters or more (Spassov, Spasov)."""
    if a == b:
        return True
    if min(len(a), len(b)) < 5 or abs(len(a) - len(b)) > 1:
        return False
    if len(a) == len(b):
        diff = [i for i in range(len(a)) if a[i] != b[i]]
        return len(diff) == 1 or (len(diff) == 2 and a[diff[0]] == b[diff[1]] and a[diff[1]] == b[diff[0]])
    a, b = (a, b) if len(a) > len(b) else (b, a)
    return any(a[:i] + a[i + 1:] == b for i in range(len(a)))


def name_score(names, sheet_name):
    """3 the same name, 2 every word of the sheet's name is one of his (or his short
    name is inside the sheet's), 1 one word shared, 0 nothing."""
    sk, sw = norm_name(sheet_name), _w(sheet_name)
    best = 0
    for n in names:
        if not n:
            continue
        if norm_name(n) == sk:
            return 3
        mw = _w(n)
        if sw and all(any(_near(x, y) for y in mw) for x in sw):
            best = max(best, 2)
        elif mw and len(mw) <= 2 and all(any(_near(x, y) for y in sw) for x in mw):
            best = max(best, 2)
        elif any(_near(x, y) for x in sw for y in mw if len(x) > 3):
            best = max(best, 1)
    return best


def squad_match(squads, people, by_sheet=None):
    """Which squad sheet row each legend at a club the sheet lists is. people:
    {uid: {club, names, role, slots}}. Returns {uid: (sheet name, how)} for those
    found and {uid: None} for those at a listed club who are not in its squad.
    Rows are matched one to one, best name first, the position breaking ties
    (the sheet's Barreirense has Carlos Manuel MAC and Carlos Silva EE, and
    Manuel Luis Carlos Silva is the left winger); a legend left over whose row
    went to another legend of the same name is flagged as a second record. No
    match by elimination: it paired Vitor at Pacos with Andrezinho."""
    out = {}
    at = defaultdict(list)
    for u, p in people.items():
        # players only: the sheet names a club's coach and president, not the
        # rest of its staff
        if p["club"] in squads and p["role"] == "player":
            at[p["club"]].append(u)

    def kind_ok(p, pos):
        # a player is never a staff row, a goalkeeper never an outfield row
        slots, staff = sheet_slots(pos)
        if staff:
            return False
        return not p["slots"] or not slots or (("GK" in slots) == p.get("gk", "GK" in p["slots"]))

    def fits(p, pos):
        slots = sheet_slots(pos)[0]
        return kind_ok(p, pos) and (not p["slots"] or not slots or bool(p["slots"] & slots))

    for cl, us in at.items():
        rows = squads[cl]
        # the sheet's positions are rough (Feliciano DC there, D L in FM): a name
        # match stands on its own, the position only breaks ties; one shared
        # word needs the position to agree
        pairs = []
        for u in us:
            for i, r in enumerate(rows):
                if not kind_ok(people[u], r[0]):
                    continue
                sc, ok = name_score(people[u]["names"], r[1]), fits(people[u], r[0])
                if sc >= 2 or (sc == 1 and ok):
                    # a tie goes to the legend whose own name is not a row at
                    # another club (Benfica's Eurico is Eurico Gomes; Eurico
                    # Caires is the sheet's Montijo row)
                    pairs.append((sc * 10 + 2 * ok - (sc < 3 and bool(people[u].get("exact_elsewhere"))), sc, u, i))
        pairs.sort(key=lambda t: -t[0])
        used_u, used_i = set(), set()
        for _t, sc, u, i in pairs:
            if u not in used_u and i not in used_i:
                out[u] = (rows[i][1], "name" if sc > 1 else "one name word")
                used_u.add(u)
                used_i.add(i)
        for u in us:
            if u in used_u:
                continue
            twin = next((i for i, r in enumerate(rows) if i in used_i and kind_ok(people[u], r[0])
                         and name_score(people[u]["names"], r[1]) >= 2), None)
            if twin is not None:
                # his row is taken by another legend of the same name: two records
                # of one person (Tiberio, Hugo Costa) - flagged, not dropped
                other = next(v for v in us if out.get(v) and out[v][0] == rows[twin][1])
                out[u] = (rows[twin][1], "duplicate of %s" % other)
            else:
                out[u] = None
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    ap.add_argument("file", help="the FM27 converted file; fixed in place")
    ap.add_argument("--fm26", help="the FM26 file it was converted from (default: "
                    "fm_26_xml_files/FMPT Legends - <country> - Squads.xml next to the repository)")
    ap.add_argument("--dry-run", action="store_true", help="classify and report, write nothing")
    ap.add_argument("--status-out", help="also write this run's statuses to this CSV (any mode)")
    ap.add_argument("--future-spells", type=lambda v: {norm_name(x) for x in v.split(",")},
                    help="only move these players' future club spells (comma-separated names); default all")
    a = ap.parse_args(argv)
    paths.refuse_old(a.file)
    import writer_lock
    writer_lock.hold('fm27_fix')
    path = a.file
    country = re.sub(r"^FMPT Legends - (.*) - target\d+.*$", r"\1", os.path.basename(path)[:-4])
    rng = random.Random(zlib.crc32(country.encode()) ^ 20261113)
    # always start from the unfixed conversion, so a rerun never fixes a fix
    keep = os.path.join(os.path.dirname(os.path.abspath(path)), "old",
                        os.path.basename(path)[:-4] + " - unfixed.xml")
    src = keep if os.path.exists(keep) else path
    fm26_file = a.fm26 or paths.fm26_file(country)

    tree, changes, created, recs, staff, names = scan(src, decisions(country).get("move"))
    staff -= players_typed_as_staff(changes, staff)
    fm26, fm27, fm24, fm17 = Edition(26), Edition(27), Edition(24), Edition(17)
    namer = fm_names.Names()
    by_sheet = sheet_clubs(country)
    squads = sheet_squads(country)
    sheet_pos = defaultdict(list)          # sheet name -> [(club id, position code)]
    for _club, did, rows in squads:
        for r in rows:
            sheet_pos[norm_name(r[1])].append((did, r[0]))

    def legend_pos(d, rs):
        """(goalkeeper?, positions rated 15+) from the file, else the newest database."""
        rat = {}
        for ed in (fm27, fm26, fm24, fm17):
            if d and ed.type(d) in (2, 3):
                rat = ed.player_block(d)
                break
        for pp in POSITIONS:
            v = last_int(rs, pp)
            if v is not None:
                rat[pp] = v
        outfield = max([v for pp, v in rat.items() if pp in PROP_SLOT and pp != "Pgoa"] or [0])
        return (rat.get("Pgoa", 0) >= max(15, outfield),
                {PROP_SLOT[pp] for pp, v in rat.items() if pp in PROP_SLOT and v and v >= 15})

    def fit_for(d, rs):
        gk, slots = legend_pos(d, rs)

        def fit(k, cl):
            codes = [pos for did, pos in sheet_pos.get(k, []) if did is not None and did == as_dbid(cl)]
            if not codes or not slots:
                return 1
            rates = []
            for pos in codes:
                ss, staff = sheet_slots(pos)
                if staff or (ss and ("GK" in ss) != gk):
                    rates.append(0)
                else:
                    rates.append(2 if ss & slots else 1)
            return max(rates)
        return fit
    hist26, hist24 = fm26_history.History(26), fm26_history.History(24)
    recs26 = scan(fm26_file)[3]            # the FM26 file's own ops, unshifted
    rebuilt = rebuild_real(fm26_file, os.path.join(ROOT, "work"), country)

    dob_of = {u: last_dob(rs) for u, rs in recs.items() if last_dob(rs)}
    # a created record edited in a later editor: that editor saved the edits under
    # its own session id, which keeps the record's high 32 bits and puts the
    # editor's new DBID in the low ones (Crisanto 3718543889831847463, FM26 edits
    # under 3718543890439258016, Felgueiras). One person: read together, removed together.
    by_high = {}
    for u in created:
        by_high.setdefault(int(u) >> 32, []).append(u)
    order = {id(r): i for i, r in enumerate(changes)}
    conts = defaultdict(list)
    for u in recs:
        iu = int(u)
        if u in created or (iu >> 32) == (iu & 0xFFFFFFFF):
            continue
        base = by_high.get(iu >> 32)
        if base and len(base) == 1:
            conts[base[0]].append(u)

    def nation_ids_loose(ws, d):
        """nation_ids plus the name index's nation - his CLUB's country, so only for
        the senior-team drop, which needs a nation to AGREE (Toloi, Candreva,
        Soldado: the records whose birth block FM27/FM26 does not give us), never
        for blocking a match."""
        out = set(nation_ids(ws, d))
        n_ = ((docs.get(d) or {}).get("nation") or {}).get("fm_id") if d else None
        if n_:
            out.add(int(n_))
        return out

    def nation_ids(ws, d):
        """Every nationality the file or the databases give him: each Pnti the file
        ever set, FM27's/FM26's main nation and the name index's."""
        out = set()
        for r in ws:
            if c.rec_prop(r) == "Pnti":
                nv = r.find('*[@id="new_value"]')
                out.update(as_dbid(int(e.get("value"))) for e in (nv.iter() if nv is not None else [])
                           if e.get("id") in ("DBID", "Nnat") and e.get("value"))
        if d:
            for ed in (fm27, fm26):
                if ed.has(d):
                    try:
                        n_ = (ed.birth_block(d) or {}).get("nation")
                    except Exception:
                        n_ = None
                    if n_:
                        out.add(n_)
            # FM26's other nationalities (Zohore: Denmark and Ivory Coast, Afobe: DR
            # Congo and England) - FM27's are not decodable. NOT the name index's
            # "nation": that is his CLUB's country (Rudiger at Real Madrid read as
            # Spanish and lost his Chelsea listing, user 2026-12-10)
            try:
                import fm27_comparativo
                out.update(fm27_comparativo.other_nations(fm26, d))
            except Exception:
                pass
        out.discard(None)
        return out

    # every way a sheet can write a nation that we can read: a sheet's cell in none
    # of them ("SWI", "ANG", "Iraque") says nothing, so it never blocks a match
    M.KNOWN_NATIONS = {M.fold(t) for k, e in namer.cache.items() if k.startswith("nation:") and isinstance(e, dict)
                       for t in [e.get("n")] + list(e.get("t") or []) if t} | {M.fold(x) for x in PT_NATIONS} | {M.fold(x) for x in SHEET_NATIONS}

    def nation_terms(ids):
        """Every way a squad sheet may write those nations: FM's name and search
        terms (its three-letter code among them), plus the Portuguese name."""
        ids = [i for i in ids if i]
        namer.fetch([("nation", i) for i in ids])
        out = set()
        for i in ids:
            e = namer.entry("nation", i) or {}
            for t in [e.get("n")] + list(e.get("t") or []):
                if t:
                    out.add(M.fold(t))
        out |= {M.fold(pt) for pt, en in list(PT_NATIONS.items()) + list(SHEET_NATIONS.items()) if M.fold(en) in out}
        return out

    def sheet_nation_hits(text, terms):
        """The sheet's nationality cell ("ITA/BRA", "Brasil") names one of them."""
        parts = [M.fold(x) for x in re.split(r"[/,;]", text or "") if x.strip()]
        return any(x in terms for x in parts)

    def nation_name(ws, d):
        """His nationality's name: the file's latest Pnti, else the database's."""
        nid = None
        for r in ws:
            if c.rec_prop(r) == "Pnti":
                nv = r.find('*[@id="new_value"]')
                v_ = [e.get("value") for e in (nv.iter() if nv is not None else []) if e.get("id") in ("DBID", "Nnat")]
                if v_:
                    nid = as_dbid(v_[0])
        if nid is None and d:
            for ed in (fm27, fm26):
                if ed.has(d):
                    try:
                        nid = (ed.birth_block(d) or {}).get("nation")
                    except Exception:
                        nid = None
                    break
        if nid is None:
            return None
        namer.fetch([("nation", nid)])
        return (namer.entry("nation", nid) or {}).get("n")

    def whole(uid, rs):
        """The record's ops with its continuations', in file order."""
        if uid not in conts:
            return rs
        return sorted(list(rs) + [r for cu in conts[uid] for r in recs[cu]], key=lambda r: order.get(id(r), 0))
    legends = {u: rs for u, rs in recs.items() if is_legend(u, rs, created)}
    real = [u for u in legends if u not in created and dbid_of(u)]
    docs = index_docs([dbid_of(u) for u in real])
    for u in real:
        doc = docs.get(dbid_of(u)) or {}
        _NAME[u] = names.get(u) or doc.get("name") or namer.person(u) or ""
        _TERMS[u] = [t for t in doc.get("search_terms", []) if " " in t]

    # created legends, for the old-twin rule (created_twin)
    twin_cands = [(u, legends[u]) for u in created if u in legends and u not in staff]
    namer.fetch([("team", int(x) // S if int(x) >= S else int(x))
                 for rs in legends.values() for x in file_club(rs)[:2] if x])
    drop = set()                   # real records whose every change is removed (old twins)
    twins = []

    head = defaultdict(list)       # uid -> ops put right before his first change
    tail = []                      # ops appended at the end of the file
    move = {}                      # old uid -> new created uid
    replace = {}                   # uid -> fresh Plhs/Pnph ops replacing his own
    status = []
    ids = Ids(fm26, fm27)
    count = Counter()
    filled24 = set()               # staff -> player whose empty attributes came from FM24
    final_club = {}                # uid -> the club he ends up at
    people = {}                    # uid -> what squad_match needs
    st_of = {}                     # uid -> his status row

    for k_, (uid, rs) in enumerate(legends.items(), 1):
        d = dbid_of(uid)
        kind = "created" if uid in created else ("real" if d else "session")
        role = "staff" if uid in staff else "player"
        # the LATEST person type decides: a record created as a player and later set
        # to non-player (Ptyp 1) is staff (Jose Gomes, Est. Amadora - user, 2026-11-15)
        last_t = last_int(whole(uid, rs), "Ptyp")
        if last_t == 1:
            role = "staff"
        elif last_t == 2:
            role = "player"     # created as a non-player, made a player later (Andre Cruz FM17, China FM16)
        name = _NAME.get(uid) or names.get(uid) or ""
        progress.say("(%d/%d) fixing %s %s (%s record)", k_, len(legends), role, name or uid, kind)
        obs, st = [], GREEN
        props = {c.rec_prop(r) for r in rs}
        if kind == "session":
            continue                    # a created record's continuation: his own record carries the status
        # a match official (referee attributes O***, no player or staff ones) is
        # neither a player nor staff: no squad, no Comparativo row, left as it is
        # (Mejuto Gonzalez, Iturralde Gonzalez in Spain - 2026-12-08)
        if any(p_ in OFFICIAL_PROPS for p_ in props) and not any(
                p_.startswith(("PD", "N")) or p_ == "Plhs" for p_ in props):
            status.append({"file": country, "uid": uid, "dbid": d, "name": name, "kind": kind,
                           "role": "official", "status": GREEN, "obs": "match official, left as is"})
            count["match official, left as is"] += 1
            continue
        plhs = [r for r in rs if c.rec_prop(r) == "Plhs"]
        if kind == "created" and role == "player" and plhs and not any(c.parse_op(r)[0] == "3" for r in plhs):
            st = PURPLE
            obs.append("created career never rebuilt by the converter - edit by hand")
            count["created, manual"] += 1
        if kind == "created" and role == "player" and plhs:
            # seasons typed in a later edition than the last birth-date edit: the
            # age may have drifted (user, 2026-11-14: Alves Nilo -1, Amilcar Cavem
            # -2; false positives accepted - it is a list to check, not a fix)
            dob_b = [c.rec_build(r) for r in rs if c.rec_prop(r) == "Pdob" and 0 < (c.rec_build(r) or 0) < 3569]
            if dob_b:
                dob_ed = c.EDITION_BY_BUILD.get(max(dob_b), max(dob_b))
                later = sorted({c.EDITION_BY_BUILD.get(c.rec_build(r), c.rec_build(r)) for r in plhs
                                if max(dob_b) < (c.rec_build(r) or 0) < 3569} - {dob_ed}, key=str)
                if later:
                    obs.append("check age: seasons typed in %s after the birth date (%s)"
                               % ("/".join(map(str, later)), dob_ed))
                    count["age to check"] += 1
        if kind == "created" and role == "player" and plhs and \
                (a.future_spells is None or norm_name(name) in a.future_spells):
            # the same career-a-year-late case on a created player (user,
            # 2026-11-14: Alberto Antonio Monteiro, Amilcar Cavem)
            own = [r for r in rs if c.rec_prop(r) in ("Plhs", "Pnph")]
            fixed, was = future_spell_fix(uid, own, rs, namer)
            if fixed:
                replace[uid] = fixed
                obs.append("his move opened on %d/%d/%d: career read a year late, moved into %d/%d"
                           % (was + (SEASON, SEASON + 1)))
                count["future spell moved (created)"] += 1
                tail.extend(contract_sync_ops(int(uid), fixed, rs, rng, obs, count))
                opened = [sp for sp in c.replay_spells([o for o in fixed if c.rec_prop(o) == "Pnph"])
                          if sp["left"] is None]
                if len(opened) > 1:
                    st = ORANGE if st == GREEN else st
                    obs.append("%d club spells left open - check which is his club" % len(opened))
            elif any(sp["left"] is None and sp["join"] is not None and int(sp["join"].get("year")) > SEASON
                     for sp in c.replay_spells([o for o in own if c.rec_prop(o) == "Pnph"])):
                # his spells and his rows tell different stories (Severiano Correia:
                # history ends in 2013, spells run to 2027) - nothing to move by rule
                st = ORANGE if st == GREEN else st
                obs.append("club spells open after 2026 and do not match his playing history - fix by hand")
        if kind == "created" and role == "player":
            pcti, open_club, join = file_club(rs)
            own = replace.get(uid) or [r for r in rs if c.rec_prop(r) in ("Plhs", "Pnph")]
            career = {as_dbid(x) for x in _career_clubs([o for o in own if c.rec_prop(o) == "Plhs"])}
            career |= {as_dbid(sp["team"][1]) for sp in c.replay_spells([o for o in own if c.rec_prop(o) == "Pnph"])
                       if sp.get("team")}
            full, short = name_parts(rs)
            now = as_dbid(pcti or open_club) if (pcti or open_club) else None
            # the squad sheet no longer moves anyone (user, 2026-11-14): a protected
            # record keeps its club, an old one at the wrong club is removed
            pick = None
            if pick:
                final_club[uid] = as_dbid(pick[0])
            if pick and as_dbid(pick[0]) != now:
                tail.extend(club_ops(int(uid), as_dbid(pick[0]), None, rng))
                obs.append("club set to %s (%s)" % (namer.club(as_dbid(pick[0])) or pick[0], pick[1]))
                count["club set (created)"] += 1
        new_uid = uid
        if kind == "real":
            t26, t27 = fm26.type(d), fm27.type(d)
            doc = docs.get(d) or {}
            fix = rebuilt.get(uid)
            ctwin = created_twin(uid, rs, twin_cands, names, dob_of, namer)
            # the user's call that this real record is the one to keep, not an old twin
            # (user, 2026-12-10: Ivan Helguera Bujia over the created Ivan Helguera Borja)
            if uid in decisions(country).get("not_twin", {}):
                ctwin = None
            # nor one the user edited in FM26/27 himself (user, 2026-12-10: Rui Areias,
            # made in FM26, read as an old twin of the created Crisanto Rodrigues)
            if ctwin and max([c.rec_build(r) or 0 for r in whole(uid, rs)] or [0]) >= M.PROTECTED_FROM:
                ctwin = None
            if ctwin and t27 is not None:
                # the legend lives on as the created record; this one only carries
                # older editions' changes to FM27's own copy of him, which would
                # make him a second player (user, 2026-11-14: drop the changes only)
                drop.add(uid)
                twins.append((uid, name, ctwin, names.get(ctwin)))
                count["old twin of a created legend, changes dropped"] += 1
                continue
            if t27 is None and ctwin:
                twins.append((uid, name, ctwin, names.get(ctwin)))
                count["already recreated in FM26"] += 1
                continue
            if t27 is None:
                twin, why = (twin_of(uid, rs, created, recs, names, dob_of) if t26 is None else (None, None))
                if twin:
                    count["already recreated in FM26"] += 1
                    continue            # the created twin is the legend; this record is dead weight
                if role == "staff":
                    status.append({"file": country, "uid": uid, "dbid": d, "name": name, "kind": kind,
                                   "role": role, "status": RED,
                                   "obs": "gone from FM27%s; staff are not recreated" % ("" if t26 else " and FM26")})
                    count["staff gone, flagged"] += 1
                    continue
                new = (900000000 * S + len(move)) if a.dry_run else ids.mint("fm27-recreate:%s" % uid)
                move[uid] = new_uid = str(new)
                h = [rlr.addr_row(new, rng)]
                if not ({"Pfna", "Psna", "Pcna", "Pfln"} & props) and doc:
                    first, last, common = nrr.split_name(doc)
                    h.append(nrr.string_op(new, "Pfna", first, rng))
                    if last:
                        h.append(nrr.string_op(new, "Psna", last, rng))
                    if common and common != " ".join(x for x in (first, last) if x):
                        h.append(nrr.string_op(new, "Pcna", common, rng))
                elif not ({"Pfna", "Psna", "Pcna", "Pfln"} & props):
                    st = RED
                    obs.append("no name anywhere - name him by hand")
                else:
                    for p, v in lost_names(props, [ed.names(d) for ed in (fm26, fm24, fm17)], doc).items():
                        h.append(nrr.string_op(new, p, v, rng))
                # FM26's record, else FM24's (user, 2026-11-13: Secretario), else
                # FM17's for the oldest (user, 2026-11-14: Bosingwa, created with no
                # nationality because no newer release has him)
                src_ed, src_name = (fm26, "FM26") if t26 else (fm24, "FM24") if fm24.has(d) else (fm17, "FM17")
                block = src_ed.player_block(d) if src_ed.type(d) in (2, 3) else {}
                h += player_block_ops(new, block, props, rng)
                prof, done = src_ed.profile_ops(new, d, props, rng, full=True) if src_ed.has(d) else ([], [])
                h += prof
                head[uid] = h
                if not (props & set(ATTRIBUTES)) and not block:
                    st = RED
                    obs.append("neither the file nor FM26/FM24/FM17 has his attributes")
                obs.insert(0, "recreated as new player %s%s" % (new, "" if t26 else " (already missing in FM26)"))
                if done:
                    obs.append("from %s: " % src_name + ", ".join(done))
                obs.append("hair colour, hair length "
                           "and preferred moves not copied yet")
                st = BLUE if st == GREEN else st
                count["recreated"] += 1
                head[uid] += reputation_ops(new, rs, props, rng, obs)
            elif role == "player" and t27 == 1 and not makes_player(rs):
                block, src_name = (fm26.player_block(d) if t26 in (2, 3) else {}), "FM26"
                if not block and fm24.type(d) in (2, 3):
                    # FM26 had him as staff too: what the file leaves empty comes
                    # from FM24 (user, 2026-11-13: Edgar Costa, not a complete profile)
                    block, src_name = fm24.player_block(d), "FM24"
                if not block and fm17.type(d) in (2, 3):
                    block, src_name = fm17.player_block(d), "FM17"
            if role == "player" and t27 == 1 and not makes_player(rs) and not block \
                    and not (props & set(ATTRIBUTES)):
                # a coach with no attributes anywhere stays a coach (user, 2026-11-14:
                # Goncalo Pedro, Joao Pedro Sousa, Antonio Ferreira, Nuno Campos)
                role = "staff"
                obs.append("staff in FM27, no attributes in the file or any database: left as staff")
                count["staff with no attributes, left as staff"] += 1
            elif role == "player" and t27 == 1 and not makes_player(rs):
                prof, done = fm26.profile_ops(int(uid), d, props, rng)
                # a staff record holds no height: the newest release that had him as
                # a player does (user, 2026-12-10: Vicente Iborra, FM24 190)
                if "Phes" not in props and not any(c.rec_prop(o) == "Phes" for o in prof):
                    for ed_, en_ in ((fm24, "FM24"), (fm17, "FM17")):
                        h_ = ed_.height(d) if ed_.type(d) in (2, 3) else None
                        if h_:
                            prof.append(build.int_op(int(uid), "Phes", h_, rng, odvl=0))
                            done.append("height %d (%s)" % (h_, en_))
                            break
                missing = [p for p in block if p in ATTRIBUTES and p not in props]
                head[uid] = [rlr.type_change(int(uid), rng)] + build.retirement_ops(int(uid), rng) \
                    + player_block_ops(uid, block, props, rng) + prof
                obs.append("staff in FM27: made a player first, retirements cleared"
                           + (", %d attribute(s) and positions from %s" % (len(missing), src_name) if block else ""))
                if src_name in ("FM24", "FM17") and missing:
                    filled24.add(uid)
                if not block and not (props & set(ATTRIBUTES)):
                    st = PURPLE
                    obs.append("no attributes in the file or in FM26")
                if done:
                    obs.append("from FM26: " + ", ".join(done))
                obs.append("body type not copied yet")
                count["staff -> player"] += 1
                head[uid] += reputation_ops(int(uid), rs, props, rng, obs)
            if role == "player":
                # every real legend: past transfers cleared (user, 2026-11-13)
                head[uid] = head.get(uid, []) + [build.past_transfers_clear(int(new_uid), rng)]
                own26 = [r for r in recs26.get(uid, []) if c.rec_prop(r) == "Plhs"]
                b24 = fm24.dob(d) if fm24.has(d) else None
                born = dob_of.get(uid)
                if fix:
                    replace[uid] = fix[0]
                    count["history rebuilt"] += 1
                    if a.future_spells is None or norm_name(name) in a.future_spells:
                        fixed, was = future_spell_fix(uid, fix[0], rs, namer)
                        if fixed:
                            replace[uid] = fixed
                            obs.append("his move opened on %d/%d/%d: career read a year late, moved into %d/%d"
                                       % (was + (SEASON, SEASON + 1)))
                            count["future spell moved"] += 1
                elif plhs and t26 is None and behind(replay_on([], plhs)) and born:
                    # lost since FM26, and the FM24 -> FM26 conversion left the whole
                    # record in FM24's frame (Secretario: born 2006, base season
                    # 2023 in the FM26 file, then +1): career and birth date both
                    # take the years still missing, FM24 +3 in all (user, 2026-11-13)
                    own = replay_on([], plhs)
                    n = behind(own)
                    rows = shifted(own, n)
                    replace[uid] = career_ops(uid, rows, namer)
                    fix = (replace[uid], n, True)
                    dob_of[uid] = plus_years(born, n)
                    tail.append(build.date_op(int(new_uid), "Pdob", dob_of[uid], rng))
                    obs.append("career and birth date still in FM24's frame: both moved %+d more "
                               "(born %d/%d/%d)" % ((n,) + dob_of[uid]))
                    count["career caught up from FM24's frame"] += 1
                elif plhs and t26 is None and not replay_on([], plhs) and hist24.rows(d) and b24 and born:
                    # lost since FM26: FM24's career, moved as his birth date is
                    n = born[2] - b24[2]
                    rows = shifted(db_rows(hist24.rows(d)), n, last=SEASON - 1)
                    replace[uid] = career_ops(uid, rows, namer)
                    fix = (replace[uid], n, True)
                    obs.append("history from FM24's database, %+d (as his date of birth): %d season(s)"
                               % (n, len(rows)))
                    count["history from FM24"] += 1
                elif plhs and is_authored(plhs):
                    count["history written in the file"] += 1     # right once shifted
                elif plhs and t26 and own26 and hist26.rows(d):
                    rows = shifted(replay_on(db_rows(hist26.rows(d)), own26), 1)
                    replace[uid] = career_ops(uid, rows, namer)
                    fix = (replace[uid], 1, False)
                    obs.append("history: FM26's rows with the file's FM26 edits, +1 (%d seasons)" % len(rows))
                    count["history replayed on FM26"] += 1
                elif plhs:
                    st = ORANGE if st == GREEN else st
                    obs.append("playing history could not be rebuilt - check it")
                # the contract follows a rewritten career (user, 2026-11-13:
                # Secretario's and Mikel Agu's joined dates stayed on the old one)
                # only careers written here: a rebuilt one keeps the file's own
                # dates, which carry real transfer days (31 August, not 1 July)
                if uid in replace and fix and not (uid in rebuilt and fix[0] is rebuilt[uid][0]):
                    tail.extend(contract_sync_ops(int(new_uid), replace[uid], rs, rng, obs, count))
                # age: FM26's date of birth moved by the same shift as the career
                if not dob_of.get(uid):
                    b = fm26_people.dob(d) if t26 else None
                    shift = real_shift(fix[0], d, hist26) if fix else None
                    if shift is None and fix and fix[2]:
                        shift = fix[1]          # no season with figures to match (Nehuen Perez)
                    if b and shift is not None:
                        dob_of[uid] = plus_years(b, shift)
                        tail.append(build.date_op(int(new_uid), "Pdob", dob_of[uid], rng))
                        obs.append("born %d/%d/%d: FM26's date moved by the career's %+d" % (dob_of[uid] + (shift,)))
                        count["birth date"] += 1
                    else:
                        st = PURPLE if st == GREEN else st
                        obs.append("no date of birth to move - set his age by hand")
                elif plhs and not fix and uid not in replace and not replay_on([], plhs):
                    # a youth prospect whose career is only a Clear: no conversion had a
                    # season to anchor him to, so his date of birth still sits in the
                    # frame of the edition that last moved it (user, 2026-12-10: Diego
                    # Llorente, last moved in FM18, read 25 instead of 17). It goes
                    # the seasons from that edition to FM26, on top of FM27's +1.
                    b26 = [r for r in recs26.get(uid, []) if c.rec_prop(r) == "Pdob"]
                    ed = c.edition_number(c.rec_build(b26[-1])) if b26 else None
                    n = (2025 - (2000 + ed - 1)) if ed and ed < 26 else 0
                    if n > 0:
                        dob_of[uid] = plus_years(dob_of[uid], n)
                        tail.append(build.date_op(int(new_uid), "Pdob", dob_of[uid], rng))
                        obs.append("empty career, birth date still in FM%d's frame: moved %+d (born %d/%d/%d)"
                                   % ((ed, n) + dob_of[uid]))
                        count["birth date caught up by edition"] += 1
                last_attr = max((c.rec_build(r) or 0 for r in rs if c.rec_prop(r) in ATTRIBUTES), default=None)
                if last_attr and last_attr < OLD_PROFILE_BEFORE and uid in filled24:
                    st = BLUE if st == GREEN else st
                    obs.append("profile from %s, its empty attributes filled from FM24 - check it"
                               % c.EDITION_BY_BUILD.get(last_attr, last_attr))
                    count["old profile, filled from FM24"] += 1
                elif last_attr and last_attr < OLD_PROFILE_BEFORE:
                    st = PURPLE if st in (GREEN, BLUE) else st
                    obs.append("profile from %s - redo by hand" % c.EDITION_BY_BUILD.get(last_attr, last_attr))
                    count["old profile"] += 1
                # club: the squad sheet's - the source of truth, also over a club an
                # older edition set in the file (user, 2026-11-14: Nogueira Santos)
                pcti, open_club, join = file_club(rs)
                team27 = str((doc.get("team") or {}).get("fm_id") or "")
                career = {as_dbid(x) for x in _career_clubs(fix[0] if fix else plhs)}
                full, short = name_parts(rs)
                now = as_dbid(pcti) if pcti else (int(team27) if team27 and team27 != "0" else None)
                pick = None             # the squad sheet moves no one (user, 2026-11-14)
                want, how = pick if pick else ((open_club, "his open club spell") if not pcti else (None, None))
                if want:
                    final_club[uid] = as_dbid(want)
                if want and as_dbid(want) != now:
                    tail.extend(club_ops(int(new_uid), as_dbid(want), join if as_dbid(want) == as_dbid(open_club or 0) else None, rng))
                    obs.append("club set to %s (%s)" % (namer.club(as_dbid(want)) or want, how))
                    count["club set"] += 1
                elif not pick and not pcti:
                    obs.append("not in the squad sheet - club left as FM27 has it")
        # negative PA for the young (user, 2026-11-13) - never over a negative PA
        # the author already set in PPAR (Ze Beto -75, Leo Kokubo -55)
        wsp = whole(uid, rs)
        pa = last_int(wsp, "PPAB")
        has_neg = any(c.rec_prop(r) == "PPAR" for r in wsp) or (pa is not None and pa < 0)
        born = dob_of.get(uid)
        if role == "player" and pa and pa > 0 and under_21(born) and not has_neg:
            code = negative_pa(pa)
            tail.append(build.int_op(int(new_uid), "PPAB", code, rng, odvl=pa))
            obs.append("PA %d -> %d" % (pa, code))
            count["negative PA"] += 1
        elif role == "player" and pa and pa > 0:
            # PA below CA is raised to CA (user, 2026-11-14)
            ca = last_int(rs, "PCAB")
            if ca is None and d and fm27.has(d):
                ca = fm27.ca_pa(d)[0]
            if ca and pa < ca:
                tail.append(build.int_op(int(new_uid), "PPAB", ca, rng, odvl=pa))
                obs.append("PA %d -> %d (below CA)" % (pa, ca))
                count["PA raised to CA"] += 1
        # the user's own values for a record, decisions "set": {uid: {"pa": n}} (user,
        # 2026-12-10: Joaquim Rife is 144 / -8)
        want = decisions(country).get("set", {}).get(str(uid), {})
        if role == "player" and want.get("pa") is not None and want["pa"] != pa:
            tail.append(build.int_op(int(new_uid), "PPAB", want["pa"], rng, odvl=pa))
            obs.append("PA %s -> %d (your call)" % (pa, want["pa"]))
            count["PA set by you"] += 1
        if role == "player" and uid not in replace:
            cs = career_season(rs)
            if cs is not None and cs != SEASON:
                st = ORANGE if st == GREEN else st
                obs.append("career reads season %d, not %d" % (cs, SEASON))
        status.append({"file": country, "uid": new_uid, "dbid": d or "", "name": name,
                       "kind": "recreated" if uid in move else kind, "role": role,
                       "status": st, "obs": "; ".join(obs)})
        st_of[uid] = status[-1]
        if uid not in final_club:
            pc, oc, _j = file_club(rs)
            cl = pc or oc or ((docs.get(d) or {}).get("team") or {}).get("fm_id") if d else (pc or oc)
            final_club[uid] = as_dbid(cl) if cl else None
        ws = whole(uid, rs)
        if uid in conts:
            # the club is the latest change of the WHOLE person (user, 2026-11-14:
            # Crisanto at Felgueiras, Manuel Abrantes at Montijo)
            pc_, oc_, _j = file_club(ws)
            if pc_ or oc_:
                final_club[uid] = as_dbid(pc_ or oc_)
        got = {}
        for r in ws:
            if c.rec_prop(r) in ("Pfna", "Psna", "Pcna", "Pfln"):
                nv = r.find('*[@id="new_value"]')
                if nv is not None:
                    got[c.rec_prop(r)] = nv.get("value") or ""
        # every value is its LATEST change (user, 2026-11-14): a negative PA lives
        # in PPAR beside PPAB (Ze Beto 103 / -75), whichever was set last is his
        ca, pa = last_int(ws, "PCAB"), None
        for r in ws:
            if c.rec_prop(r) in ("PPAB", "PPAR"):
                nv = r.find('*[@id="new_value"]')
                if nv is not None and (nv.get("value") or "").lstrip("-").isdigit():
                    pa = int(nv.get("value"))
        for ed in (fm27, fm26, fm24, fm17):
            if (ca is None or pa is None) and d and ed.type(d) in (2, 3):
                eca, epa = ed.ca_pa(d)
                ca = eca if ca is None else ca
                pa = epa if pa is None else pa
        if ca and pa is not None and 0 < pa < ca:
            pa = ca                     # raised above
        born_ = dob_of.get(uid)
        if (role == "player" and pa and pa > 0 and under_21(born_)
                and not any(c.rec_prop(r) == "PPAR" for r in ws)):
            pa = negative_pa(pa)        # what the negative-PA rule writes
        if decisions(country).get("set", {}).get(str(uid), {}).get("pa") is not None:
            pa = decisions(country)["set"][str(uid)]["pa"]
        # protected: edited in FM26 or FM27 (user, 2026-11-14 - FM24 builds are
        # also what the FM24->FM26 converter stamped on its own rebuilds)
        protected = max([c.rec_build(r) or 0 for r in ws] or [0]) >= M.PROTECTED_FROM
        edited24 = edited_in_fm24(ws)
        if uid in move:
            edited24 = protected = False    # FM26 had already lost him: nobody saw this record
        loan = None
        for r in ws:
            if c.rec_prop(r) == "PLcl":
                nv = r.find('*[@id="new_value"]')
                t_ = [e.get("value") for e in (nv.iter() if nv is not None else []) if e.get("id") == "Ttea"]
                loan = as_dbid(t_[0]) if t_ else None
        for ed in (fm27, fm26):
            if d and ed.has(d):
                for k_, v_ in ed.names(d).items():
                    got.setdefault(k_, v_)          # the file's own change wins
                break
        people[uid] = {"club": final_club[uid], "role": role,
                       "name": M.rule_name(got, (namer.person(d) if d else None) or name),
                       "ca": ca, "pa": pa, "dob": last_dob(ws) or dob_of.get(uid), "protected": protected,
                       "fm24": edited24, "loan": loan, "slots": legend_pos(d, ws)[1],
                       "nation": nation_name(ws, d), "nation_ids": nation_ids(ws, d), "nation_ids_loose": nation_ids_loose(ws, d),
                       "same_player": str(uid) in decisions(country).get("same_player", {}), "file_club": any(file_club(ws)[:2]),
                       "nation_terms": nation_terms(nation_ids(ws, d)), "groups": M.slot_groups(*legend_pos(d, ws)),
                       # staff: ability as staff (Ncra/Npta) and the contract job (PCJO)
                       "nca": last_int(ws, "Ncra"), "npa": last_int(ws, "Npta"), "job": last_int(ws, "PCJO")}

    if os.environ.get("FMPT_DUMP_PEOPLE"):
        json.dump({u: {k: (sorted(v) if isinstance(v, set) else v) for k, v in L.items()}
                   for u, L in people.items()}, open(os.environ["FMPT_DUMP_PEOPLE"], "w", encoding="utf-8"),
                  ensure_ascii=False, default=str)
    # who stays, and his Comparativo row: fm27_membership (user's rules, 2026-11-14)
    progress.say("membership: matching %d players to the Comparativo", sum(1 for p in people.values() if p["role"] != "staff"))
    namer.fetch([("team", p["club"]) for p in people.values() if p["club"]])
    club_cache = build._club_cache()

    def resolve(text, nation):
        hit = build.resolve_club(text, nation, club_cache)
        return as_dbid(hit["id"]) if hit else None

    clubs = M.Clubs(namer, resolve)
    grid = json.load(open(os.path.join(ROOT, "work", "players_now.json"), encoding="utf-8"))["values"]
    comp_rows = []
    for n, r in enumerate(grid[1:], start=2):
        r = (r + [""] * 12)[:12]
        # every row, of any Editor File, except the rows an earlier run of this
        # same file appended (DB column empty): a rerun must not match a legend
        # to his own appended row (Portugal's appended block starts at 1483)
        if r[1] and not (r[9] == country and not r[5].strip()):
            comp_rows.append((n, r[1], r[7], r[8], r[3], r[4], r[2], r[6]))
    aliases = {}
    xp = os.path.join(ROOT, "work", "comparativo_%s_extra_uids.json" % country.lower())
    if os.path.exists(xp):
        tsv = os.path.join(ROOT, "work", "comparativo_%s_extra.tsv" % country.lower())
        keys = [ln.split("\t")[0].split("|")[0] for ln in open(tsv, encoding="utf-8").read().splitlines()]
        for u, k in zip(json.load(open(xp, encoding="utf-8")), keys):
            aliases.setdefault(u, []).append(k)
    # hand decisions: names a legend also goes by (user, 2026-11-15: Georgi Slavkov
    # is the squad sheet's Georges Slavkov)
    ap = os.path.join(ROOT, "legends", "%s_name_aliases.json" % country.lower())
    if os.path.exists(ap):
        for u, ns in json.load(open(ap, encoding="utf-8")).items():
            if not u.startswith("_"):
                aliases.setdefault(u, []).extend(ns)
    players = {u: p for u, p in people.items() if p["role"] == "player"}
    verdict = M.decide(players, comp_rows, fm27_sheets.load(), clubs,
                       lambda a_, b_: club_family(a_, b_, namer), lambda x: SHEET_NATION.get(x["sheet"]), aliases,
                       lambda code: sheet_slots(code)[0])
    # the user's own pairing of a legend with a Comparativo row, decisions "set":
    # {uid: {"row": n}} (user, 2026-12-10: Joaquim Rife is row 930, Joaquin Rife)
    for u_, w_ in decisions(country).get("set", {}).items():
        if u_ in players and w_.get("row"):
            verdict[u_] = {"how": "row", "row": int(w_["row"]), "row_name": players[u_]["name"]}
    taken = {v["row"] for v in verdict.values() if v.get("row")}
    back = M.moved_back(players, comp_rows, verdict, taken)
    for uid, (rown, team, nation) in back.items():
        cid = resolve(team, nation)
        if not cid:
            continue
        was = players[uid]["club"]
        verdict[uid] = {"how": "row", "row": rown, "row_name": players[uid]["name"], "moved_back": cid}
        players[uid]["club"] = cid
        final_club[uid] = cid
        row = st_of[uid]
        tail.extend(club_ops(int(row["uid"]), cid, None, rng))
        row["status"] = YELLOW if row["status"] in (GREEN, BLUE, ORANGE) else row["status"]
        row["obs"] = "; ".join(x for x in [row["obs"].split("; not in the Comparativo")[0] if row["obs"] else "",
                                          "FM27 moved him to %s; club set back to %s (Comparativo)" % (
                                              namer.club(was) or was, namer.club(cid) or team)] if x)
        count["FM27 move undone"] += 1
    # no club in the file, but the squad sheets list him at one club: he goes there
    # (user, 2026-12-09, squad sheet first)
    for uid, (team, nation, where, _pos) in M.sheet_home(players, verdict, fm27_sheets.load(),
                                                    lambda x: SHEET_NATION.get(x["sheet"])).items():
        cid = resolve(team, nation)
        if not cid:
            continue
        was = players[uid]["club"]
        verdict[uid] = {"how": "sheet", "sheet": where, "club": cid}
        players[uid]["club"] = cid
        final_club[uid] = cid
        tail.extend(club_ops(int(st_of[uid]["uid"]), cid, None, rng))
        row = st_of[uid]
        row["status"] = YELLOW if row["status"] in (GREEN, BLUE, ORANGE) else row["status"]
        row["obs"] = "; ".join(x for x in [row["obs"], "no club in the file; set to %s, where the squad sheets list him (%s), FM27 had %s"
                                           % (namer.club(cid) or team, where, namer.club(was) or was or "no club")] if x)
        count["club set from the squad sheets"] += 1
    # his changes belong in another file: another country's FM26 file also edits him
    # and its changes are NEWER, or as new and MORE of them (user, 2026-12-10: Sydney
    # van Hooijdonk, Portugal 65 changes vs the Netherlands 3, both FM26, is
    # Portugal's; Samu Aghehowa and Marcus Edwards, edited in FM26 in Portugal and
    # only before elsewhere, are Portugal's; Abel Ruiz likewise) - every change here dropped
    for uid, v in list(verdict.items()):
        if v.get("how") in ("row", "removed"):
            continue
        dbid = st_of[uid].get("dbid")
        others = sorted(f for f in OTHER_FILES.get(str(dbid), set()) if f != country) if dbid else []
        if not others:
            continue
        # recency counts as "edited in FM26 or not": one stray FM19 change in Other
        # Nations is not newer work than 39 FM17/FM18 changes here (Jonathan Viera)
        rank = lambda f: (lambda b, n: (b >= M.PROTECTED_FROM, n))(*fm26_stats(f).get(str(uid), (0, 0)))
        mine = fm26_stats(country).get(str(uid), (0, 0))
        best = max(others, key=rank)
        theirs = tuple(fm26_stats(best).get(str(uid), (0, 0)))
        if rank(best) > rank(country):
            ed = lambda b: "FM%s" % c.edition_number(b) if b else "-"
            verdict[uid] = {"how": "removed", "why": "his changes belong in the %s file (%d changes there, last in %s; "
                            "%d here, last in %s)" % (best, theirs[1], ed(theirs[0]), mine[1], ed(mine[0]))}
            count["removed: newer or more changes in another file"] += 1
    build._club_cache_save(club_cache)
    # the user's own verdicts, legends/<country>_decisions.json {"remove": {uid: why}}:
    # a record he decided to remove goes whatever the rules say (Adolfo Aldana's
    # two Coruna records, Spain - user, 2026-12-08)
    # moved to a senior team: held because a SENIOR squad tab lists him at another
    # club, and his name and one of his nationalities agree with that row (user,
    # 2026-12-09: Toloi, a Goias legend the Serie A - Atual tab has at Atalanta) -
    # every change dropped. Youth tabs and protected (FM26/27) records stay held.
    for uid, v in list(verdict.items()):
        if v.get("how") != "hold" or not v.get("other") or players[uid].get("protected"):
            continue
        # a one-word name is too common to prove it is him (user, 2026-12-09: Paulinho,
        # a Corinthians legend matched to a Livorno Paulinho) - stays held; a free-agent
        # tab or a row with no club is no senior team (Felipe, Jogadores livres)
        if len((players[uid].get("name") or "").split()) < 2:
            continue
        terms = nation_terms(players[uid].get("nation_ids_loose") or set())
        hit = next((x for x in v["other"] if not x["youth"] and (x.get("club") or "").strip()
                    and "livre" not in M.fold(x.get("tab") or "")
                    and sheet_nation_hits(x.get("nation"), terms)), None)
        # the Other Nations file has no sheet of its own: a player's own country's
        # tab in the Avulsos sheets is his home sheet (user, 2026-12-12: Debattista,
        # Schembri, Kink, Lindpere, Hatunic, Meskovic were dropped instead of moved)
        home_tab = None
        if hit and country == "Other Nations" and (hit.get("sheet") or "").startswith("Avulsos"):
            for nid in players[uid].get("nation_ids_loose") or ():
                if nid and sheet_nation_hits(hit.get("tab"), nation_terms({nid})):
                    home_tab = (namer.entry("nation", nid) or {}).get("n")
                    break
        if hit and (hit["sheet"] == OWN_SHEET.get(country) or home_tab):
            cid = resolve(hit["club"], home_tab or SHEET_NATION.get(hit["sheet"]))
            if cid:
                was = players[uid]["club"]
                where = "%s / %s: %s" % (hit["sheet"], hit["tab"], hit["name"])
                verdict[uid] = {"how": "sheet", "sheet": where, "club": cid, "own_sheet": True}
                players[uid]["club"] = cid
                final_club[uid] = cid
                tail.extend(club_ops(int(st_of[uid]["uid"]), cid, None, rng))
                row = st_of[uid]
                row["status"] = YELLOW if row["status"] in (GREEN, BLUE, ORANGE) else row["status"]
                row["obs"] = "; ".join(x for x in [row["obs"], "club set to %s, where his own country's squad sheet "
                                                   "lists him (%s); the file had %s" % (
                                                       namer.club(cid) or hit["club"], where, namer.club(was) or was or "no club")] if x)
                count["club set from his own country's squad sheet"] += 1
                continue
        if hit:
            verdict[uid] = {"how": "removed", "moved_senior": True,
                            "why": "moved to a senior team: %s / %s has him at %s (%s) - changes dropped"
                                   % (hit["sheet"], hit["tab"], hit["club"], hit.get("nation"))}
            count["removed: moved to a senior team"] += 1
    user_remove = decisions(country).get("remove", {})
    for uid, why in user_remove.items():
        if uid.startswith("_"):
            continue
        if uid in verdict:
            verdict[uid] = {"how": "removed", "why": "removed by you: " + why}
        else:
            # not judged by membership (an old twin, staff): dropped here
            drop.add(uid)
            drop.update(conts.get(uid, []))
            if uid in move:
                drop.add(move[uid])
            count["removed by you"] += 1
    gone = []
    for uid, v in verdict.items():
        row = st_of[uid]
        if v["how"] == "removed":
            drop.add(uid)
            drop.update(conts.get(uid, []))
            if uid in move:
                drop.add(move[uid])
            gone.append(uid)
            row["status"] = "dropped"
            row["obs"] = v["why"] + " - every change dropped"
            count["removed (not in Comparativo or squad sheets)"] += 1
        elif v["how"] == "ask":
            row["status"] = ORANGE if row["status"] in (GREEN, BLUE) else row["status"]
            row["obs"] += ("; " if row["obs"] else "") + v["why"] + " - FM24 record, kept until you decide"
            count["FM24 record not found - asked"] += 1
        elif v["how"] == "hold":
            row["status"] = ORANGE if row["status"] in (GREEN, BLUE) else row["status"]
            row["obs"] += ("; " if row["obs"] else "") + v["why"] + " - kept until you decide"
            count["held: sheets list him at another club"] += 1
        elif v["how"] == "protected":
            row["status"] = ORANGE if row["status"] in (GREEN, BLUE) else row["status"]
            row["obs"] += ("; " if row["obs"] else "") + v["why"] + " - kept (FM24+ record), added to the Comparativo"
            count["kept, protected, not found"] += 1
        if v.get("near"):
            row["obs"] += ("; " if row["obs"] else "") + "the squad sheet spells him %s" % v["near"]
            count["matched on a near spelling"] += 1
        if v.get("shared_row"):
            row["status"] = ORANGE if row["status"] in (GREEN, BLUE) else row["status"]
            row["obs"] += ("; " if row["obs"] else "") + "shares Comparativo row %d with %s" % (
                v["row"], ", ".join(st_of[u]["name"] for u in v["shared_row"]))
    with open(os.path.join(ROOT, "work", "%s_membership.json" % country.lower()), "w", encoding="utf-8") as fh:
        json.dump({st_of[u]["uid"]: dict(v, name=players[u]["name"], club=players[u]["club"],
                                         ca=players[u]["ca"], pa=players[u]["pa"],
                                         protected=players[u]["protected"])
                   for u, v in verdict.items()}, fh, ensure_ascii=False, indent=0)
    print("membership:", dict(Counter(v["how"] for v in verdict.values())))
    # staff, for the Comparativo Staff tab (matched by work/staff_membership.py)
    progress.say("membership: matching the staff to the Staff tab")
    def other_staff():
        """Real staff the file edits only on their staff fields (chairmen, directors,
        coaches with no playing history): not legends, but rows of the Staff tab."""
        out_ = {}
        us = [u for u in recs if u not in legends and dbid_of(u) and (
            u in staff or (fm27.has(dbid_of(u)) and fm27.type(dbid_of(u)) == 1))]
        dd = index_docs([dbid_of(u) for u in us])
        for u in us:
            rs, d = recs[u], dbid_of(u)
            got = {}
            for r in rs:
                if c.rec_prop(r) in ("Pfna", "Psna", "Pcna", "Pfln"):
                    nv = r.find('*[@id="new_value"]')
                    if nv is not None:
                        got[c.rec_prop(r)] = nv.get("value") or ""
            if fm27.has(d):
                for k_, v_ in fm27.names(d).items():
                    got.setdefault(k_, v_)
            doc = dd.get(d) or {}
            pc, oc, _j = file_club(rs)
            cl = pc or oc or (doc.get("team") or {}).get("fm_id")
            cl = as_dbid(cl) if cl else None
            builds = [c.rec_build(r) or 0 for r in rs]
            out_[u] = {"name": M.rule_name(got, doc.get("name") or namer.person(d) or names.get(u) or ""),
                       "club": cl, "club_name": namer.club(cl) if cl else None,
                       "ca": last_int(rs, "Ncra"), "pa": last_int(rs, "Npta"), "job": last_int(rs, "PCJO"),
                       "dob": last_dob(rs), "protected": max(builds or [0]) >= M.PROTECTED_FROM,
                       "fm24": edited_in_fm24(rs), "nation": nation_name(rs, d), "in_fm27": fm27.has(d),
                       "status": GREEN if fm27.has(d) else RED,
                       "obs": "" if fm27.has(d) else "gone from FM27; staff are not recreated", "legend": False,
                       # FM27's own staff the file only touches (Ptaj, a club set): they may
                       # claim a Staff tab row (Mariano Maroto, PSJO only), nothing else
                       "pool_only": u not in staff}
        namer.fetch([("team", v["club"]) for v in out_.values() if v["club"]])
        for v in out_.values():
            v["club_name"] = namer.club(v["club"]) if v["club"] else None
        return out_
    sstaff = {u: {"name": p["name"], "club": p["club"], "ca": p["nca"], "pa": p["npa"], "job": p["job"],
                  "dob": p["dob"], "protected": p["protected"], "fm24": p["fm24"], "nation": p["nation"],
                  "file_club": p["file_club"], "legend": True,
                  "in_fm27": True, "status": st_of[u]["status"], "obs": st_of[u]["obs"]}
              for u, p in people.items() if p["role"] == "staff"}
    others = other_staff()
    for u, v in others.items():
        v["file_club"] = any(file_club(recs[u])[:2])
    # staff twins (user, 2026-11-15, the old-twin rule): a real record whose
    # person the file already carries as a created staff legend - same name, same
    # club. FM26 and FM27 lost the real one (Pinto da Costa, Quinito, Jesualdo):
    # every change on it is dropped.
    fam = lambda a_, b_: club_family(a_, b_, namer)
    sverdict = {}
    for u, v in list(others.items()):
        for lu, L in sstaff.items():
            if M.name_tier(v["name"], L["name"]) >= 3 and v["club"] and L["club"] and fam(v["club"], L["club"]):
                sverdict[u] = {"how": "twin", "twin": st_of[lu]["uid"],
                               "why": "second record of %s (created %s)" % (L["name"], st_of[lu]["uid"])}
                drop.add(u)
                drop.update(conts.get(u, []))
                count["staff twin dropped"] += 1
                break
    sstaff.update({u: v for u, v in others.items() if u not in sverdict})
    sgrid = json.load(open(os.path.join(ROOT, "work", "staff_now.json"), encoding="utf-8"))["values"]
    srows = [(n, r[0], r[1], r[2], r[3], r[6]) for n, r in enumerate(sgrid[1:], start=2) if r and r[7] == country]
    sverdict.update(M.decide_staff(sstaff, srows, fm27_sheets.load(), clubs, fam, lambda x: SHEET_NATION.get(x["sheet"])))
    for u in [u for u, v in sverdict.items() if (sstaff.get(u) or {}).get("pool_only") and v["how"] != "row"]:
        del sverdict[u]
    # FM27 moved him and the file never re-clubs him: his row's club, set back
    # (Sergio Fonseca AVS -> Academico de Viseu, Marco Couto -> Moreirense)
    staken = {v["row"] for v in sverdict.values() if v.get("row")}
    home = FILE_NATION.get(country, country)
    back = M.moved_back(sstaff, [(n, nm, tm, home, ca, pa) for n, nm, _r, ca, pa, tm in srows],
                        sverdict, staken)
    # the user's own staff matches, decisions "staff_row": {uid: {"row": n}}: his
    # Staff-tab row, club set back to that row's club (Alfonso Garcia: FM27 has him
    # at Aguilas and he is on no squad sheet, so moved_back (sheet finds only) never paired him with his
    # Almeria row - user, 2026-12-08)
    by_row = {n: (n, tm, home) for n, _nm, _r, _ca, _pa, tm in srows}
    for u, d in decisions(country).get("staff_row", {}).items():
        if u in sstaff and d.get("row") in by_row:
            back[u] = by_row[d["row"]]
    for u, (rown, team, nation) in back.items():
        cid = resolve(team, nation)
        if not cid:
            continue
        was = sstaff[u]["club"]
        sverdict[u] = {"how": "row", "row": rown, "moved_back": cid, "append": False}
        sstaff[u]["club"] = cid
        tail.extend(club_ops(int(st_of[u]["uid"]) if u in st_of else int(u), cid, None, rng))
        sstaff[u]["status"] = YELLOW
        sstaff[u]["obs"] = "FM27 moved him to %s; club set back to %s (Comparativo)" % (
            namer.club(was) or was or "no club", namer.club(cid) or team)
        count["staff FM27 move undone"] += 1
    # no club in the file, the squad sheets list him at one club: he goes there
    # (user, 2026-12-09: Unai Emery, Sevilla's T, whom FM27 has at Aston Villa)
    for u, (team, nation, where, pos) in M.sheet_home(sstaff, sverdict, fm27_sheets.load(),
                                                  lambda x: SHEET_NATION.get(x["sheet"])).items():
        cid = resolve(team, nation)
        if not cid or (sverdict.get(u) or {}).get("how") == "twin":
            continue
        was = sstaff[u]["club"]
        sverdict[u] = {"how": "sheet", "sheet": where,
                       "append": sstaff[u].get("job") == M.HEAD_COACH or M.plain(pos).strip(". ") in ("t", "treinador")}
        sstaff[u]["club"] = cid
        sstaff[u]["club_name"] = namer.club(cid) or team
        tail.extend(club_ops(int(st_of[u]["uid"]) if u in st_of else int(u), cid, None, rng))
        sstaff[u]["status"] = YELLOW
        sstaff[u]["obs"] = "no club in the file; set to %s, where the squad sheets list him (%s), FM27 had %s" % (
            namer.club(cid) or team, where, namer.club(was) or was or "no club")
        count["staff club set from the squad sheets"] += 1
    for u, v in sverdict.items():
        if v["how"] == "removed":
            drop.add(u)
            drop.update(conts.get(u, []))
            count["staff removed (not in the Staff tab or squad sheets)"] += 1
            if u in st_of:
                st_of[u]["status"] = "dropped"
                st_of[u]["obs"] = v["why"] + " - every change dropped"
        elif v["how"] == "protected" and sstaff[u]["status"] == GREEN:
            sstaff[u]["status"] = ORANGE
            sstaff[u]["obs"] = v["why"] + " - kept (FM26/27 record)"
        if v["how"] != "twin" and not sstaff[u]["in_fm27"]:
            sstaff[u]["status"], sstaff[u]["obs"] = RED, "gone from FM27; staff are not recreated"
    with open(os.path.join(ROOT, "work", "%s_staff.json" % country.lower()), "w", encoding="utf-8") as fh:
        json.dump({(st_of[u]["uid"] if u in st_of else u): dict(sstaff.get(u) or others.get(u),
                                                                club_name=namer.club((sstaff.get(u) or others[u])["club"])
                                                                if (sstaff.get(u) or others[u])["club"] else None, **v)
                   for u, v in sverdict.items()}, fh, ensure_ascii=False, indent=0)
    print("staff:", dict(Counter(v["how"] for v in sverdict.values())),
          "new rows:", sum(1 for v in sverdict.values() if v.get("append")))

    print("%s: %d legends; %s" % (country, len(status), dict(count)))
    for u, n, cu, cn in twins:
        print("  old twin: %s %s -> created %s %s%s" % (u, n, cu, cn, " (changes dropped)" if u in drop else ""))
    print("status:", dict(Counter(s["status"] for s in status)))
    for u in gone:
        print("  dropped: %s %s at %s - %s" % (u, people[u]["name"], namer.club(final_club[u]) or final_club[u],
                                              verdict[u]["why"]))
    if a.status_out:
        with open(a.status_out, "w", newline="", encoding="utf-8") as fh:
            w = csv.DictWriter(fh, fieldnames=STATUS_COLS, lineterminator="\n", extrasaction="ignore")
            w.writeheader()
            w.writerows(status)
    if a.dry_run:
        return

    progress.say("writing the fixed changes back into %s", os.path.basename(path))
    # write: head ops before each person's first change; his own playing history
    # and club spells swapped for the rebuilt ones where they were rebuilt;
    # moved records retargeted; tail ops at the very end (after every club change)
    out, started, placed = [], set(), set()
    for rec in list(changes):
        u = rec.find('large[@id="db_unique_id"]')
        uid = u.get("value") if u is not None else None
        if uid in drop or (c.rec_prop(rec) == "ADDR" and any(
                el.get("value") in drop for el in rec.iter("large") if el.get("id") == "db_unique_id")):
            continue
        if uid in head and uid not in started:
            out.extend(head[uid])
            started.add(uid)
        if uid in replace and c.rec_prop(rec) in ("Plhs", "Pnph"):
            if uid not in placed:
                for op in replace[uid]:
                    op = copy.deepcopy(op)
                    op.find('large[@id="db_unique_id"]').set("value", move.get(uid, uid))
                    out.append(op)
                placed.add(uid)
            continue
        if uid in move and c.rec_prop(rec) != "ADDR":
            u.set("value", move[uid])
        out.append(rec)
    out.extend(t for t in tail if t.find('large[@id="db_unique_id"]').get("value") not in drop)
    for rec in list(changes):
        changes.remove(rec)
    changes.extend(out)

    os.makedirs(os.path.dirname(keep), exist_ok=True)
    if not os.path.exists(keep):
        shutil.copy2(path, keep)
    tree.write(path, encoding="unicode", xml_declaration=False)
    print("fixed in place: %s (%d records retargeted, %d histories rebuilt); unfixed copy: %s" % (
        path, len(move), len(placed), keep))

    rows = []
    if os.path.exists(STATUS):
        rows = [r for r in csv.DictReader(open(STATUS, encoding="utf-8")) if r["file"] != country]
    rows += status
    os.makedirs(os.path.dirname(STATUS), exist_ok=True)
    with open(STATUS, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=STATUS_COLS, lineterminator="\n", extrasaction="ignore")
        w.writeheader()
        w.writerows(sorted(rows, key=lambda r: (r["file"], r["name"].lower(), r["uid"])))
    print("statuses -> %s" % STATUS)


def real_shift(ops, d, hist):
    """How many years the legend's career sits after the real one: each season of
    the rebuilt career that records figures is matched to FM26's own row with the
    same club, appearances and goals, and the most common gap wins. Not the
    rebuild's own shift - a career the FM24 conversion already rewrote is read as
    written, so that shift is only FM26 -> FM27 (Marco Baixinho +1 against the
    +15 that puts his birth in 2004, user 2026-11-13)."""
    import clean_import as ci
    real = defaultdict(list)
    for r in hist.rows(d):
        if r["club"] and (r["apps"] or 0) > 0:
            real[(str(r["club"]), r["apps"], r["gols"] or 0)].append(r["year"])
    gaps = Counter()
    for r in ci.replay([o for o in ops if c.rec_prop(o) == "Plhs"]):
        k = (ci.club_key(r), r["apps"], r["gols"] or 0)
        if r["year"] and (r["apps"] or 0) > 0 and k in real:
            for y in real[k]:
                gaps[r["year"] - y] += 1
    return gaps.most_common(1)[0][0] if gaps else None


def _career_clubs(ops):
    """Club ids a playing-history op list names, in values or snapshots."""
    out = set()
    for r in ops:
        _l, _c, val, st = c.parse_op(r)
        for ref in ((st or {}).get("club"),
                    c.club_of(val) if val is not None and val.tag == "record" else None):
            if ref:
                out.add(str(ref[1]))
    return out


if __name__ == "__main__":
    main()
