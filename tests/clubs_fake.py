"""A stand-in for fm_names.Names over tests/fixtures/clubs.json - real FM club
names and search terms, so the club tests need no network and no cache."""
import json, os
import fm27_fix as F
import fm27_membership as M

CLUBS = json.load(open(os.path.join(os.path.dirname(__file__), "fixtures", "clubs.json"), encoding="utf-8"))


class FakeNamer:
    def entry(self, kind, cid):
        return CLUBS.get(str(F.as_dbid(cid))) if kind == "team" and cid else None

    def fetch(self, items):
        pass

    def club(self, cid):
        e = self.entry("team", cid)
        return e and e["n"]


NAMER = FakeNamer()


def resolve(text, nation):
    """Exact name or search term only - the real resolver asks the index."""
    t = M.fold(text)
    for k, v in CLUBS.items():
        if t in {M.fold(v["n"])} | {M.fold(x) for x in v["t"]}:
            return int(k)
    return None


CLUBS_M = M.Clubs(NAMER, resolve)


def family(a, b):
    return F.club_family(a, b, NAMER)


def same(text, cid):
    return CLUBS_M.same(text, None, cid, family)
