"""national-football-teams.com parser.

Primary source for anyone with international caps: per-season club, apps,
goals, division level (roman numerals), plus the position and the caps.

Two inputs, told apart by their first line:
- the text the nft bookmark saves (sources/nft_extract.js, "url: ..." first):
  the site as redesigned in late 2026, which a script can no longer fetch
  (bot check) and which lists caps per YEAR, not per match;
- the old HTML pages still in cache/ (schema.org markup, table.clubs), read
  by the original parsers below.
"""
import os
import re
import time
import urllib.request

UA = ("Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/124.0 Safari/537.36")
CACHE_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "cache")
DELAY = 2.5


def saved_name(url):
    """The cache name a page saved by the nft bookmark is stored under
    (create_legends --import-downloads): nft_player_<site id>.txt."""
    m = re.search(r"/player/(\d+)(?:/|\.html)", url or "")
    return "nft_player_%s.txt" % m.group(1) if m else None


ROMAN = {1: "I", 2: "II", 3: "III", 4: "IV", 5: "V", 6: "VI", 7: "VII", 8: "VIII"}


def is_text(data):
    """The bookmark's text, not an HTML page."""
    return bool(data) and data.startswith("url: ")


def _field(data, key):
    m = re.search(r"^%s: ?(.*)$" % key, data, re.M)
    return m.group(1).strip() if m else ""


def _lines(data, key):
    return [l[len(key) + 2:].split(";") for l in data.splitlines() if l.startswith(key + ": ")]


def _num(v):
    v = (v or "").strip()
    return int(v) if v.isdigit() else None


def fetch(url, cache_name):
    """GET url, cached under creator/cache/. A hit skips the delay. A page the
    user saved with the nft bookmark (the site's bot check refuses scripts)
    comes first."""
    os.makedirs(CACHE_DIR, exist_ok=True)
    saved = saved_name(url)
    if saved and saved != cache_name:
        sp = os.path.join(CACHE_DIR, saved)
        if os.path.exists(sp):
            data = open(sp, encoding="utf-8", errors="replace").read()
            if "not a bot" not in data[:3000]:
                return data
    path = os.path.join(CACHE_DIR, cache_name)
    if os.path.exists(path):
        data = open(path, encoding="utf-8", errors="replace").read()
        if "not a bot" not in data[:2000]:
            return data
        os.remove(path)             # a bot-check page cached by an older run
    req = urllib.request.Request(url, headers={"User-Agent": UA})
    data = urllib.request.urlopen(req, timeout=30).read().decode("utf-8", "replace")
    # the site's bot check answers instead of the profile: not a page, and never
    # cached, or every later run reads it as an empty profile (2026-12-08)
    if "not a bot" in data[:2000]:
        time.sleep(DELAY)
        return None
    open(path, "w", encoding="utf-8").write(data)
    time.sleep(DELAY)
    return data


def position(html):
    """"Centre Back (CB)" -> ("Centre Back", "CB"). The redesigned site gives
    the name only: ("Centre Back", None)."""
    if is_text(html):
        v = _field(html, "position")
        return (v.title() if v.isupper() else v, None) if v else (None, None)
    m = re.search(r'itemprop="positionName">([^<]+)</span>.*?itemprop="positionAbbreviation">'
                  r'([^<]+)</span>', html, re.S)
    return (m.group(1).strip(), m.group(2).strip()) if m else (None, None)


def dob(html):
    """(day, month, year) from the profile header, or None."""
    if is_text(html):
        m = re.match(r"(\d{4})-(\d{2})-(\d{2})", _field(html, "dob"))
        return (int(m.group(3)), int(m.group(2)), int(m.group(1))) if m else None
    m = re.search(r'itemprop="birthDate">(\d{4})-(\d{2})-(\d{2})<', html)
    if m:
        return int(m.group(3)), int(m.group(2)), int(m.group(1))
    return None


def birthplace(html):
    """The town of birth as the page writes it, or None."""
    if is_text(html):
        return _field(html, "birthplace") or None
    m = re.search(r'itemprop="birthPlace">([^<]+)<', html)
    return m.group(1).strip() if m else None


def clubs(html):
    """Season rows, newest first (the page's own order) - the primary evidence for
    the career table. Two clubs in one season are listed later-club-first, as the
    page shows them; the caller reverses to chronological order.

    Each row: dict(season="2004/05", club="AC Fiorentina", apps=int, goals=int,
    level="I"|"II"|... or None, nation=the club's country as the site names it)."""
    if is_text(html):
        out = []
        for c in _lines(html, "club"):
            season, club, nation, level, apps, goals = (c + [""] * 6)[:6]
            lv = _num(level)
            out.append({"season": season, "club": club or None, "apps": _num(apps), "goals": _num(goals),
                        "level": ROMAN.get(lv) if lv else None, "nation": nation or None})
        return out
    start = html.find('<table class="table clubs')
    if start < 0:
        return []
    end = html.index("</table>", start)
    block = html[start:end]
    rows = re.findall(r"<tr>(.*?)</tr>", block, re.S)
    out = []
    for r in rows:
        season_m = re.search(r'class="season" data-order="\d+">([^<]+)<', r)
        if not season_m:
            continue
        club_m = re.search(r'<a href="/club/\d+/[^/]+/[^"]+\.html"\s*>\s*\n?\s*([^\n<]+)', r)
        # "-" (no figures known) is data-order="-1": blank, never 0 - a real
        # 0 is data-order="0" (Diallo: Mali 1981-87 are "-", Sporting 1987/88 is 0)
        m_m = re.search(r'class="stats matches" data-order="(-?\d+)"', r)
        g_m = re.search(r'class="stats goals" data-order="(-?\d+)"', r)
        num = lambda m: int(m.group(1)) if m and int(m.group(1)) >= 0 else None
        lvl_m = re.search(r'title="[^"]+">([IV]+)</abbr>', r)
        nat_m = re.search(r'href="/country/\d+/[^/]+/([^"/]+)\.html"', r)
        out.append({
            "season": season_m.group(1),
            "club": club_m.group(1).strip() if club_m else None,
            "apps": num(m_m),
            "goals": num(g_m),
            "level": lvl_m.group(1) if lvl_m else None,
            "nation": nat_m.group(1).replace("_", " ") if nat_m else None,
        })
    return out


def matches(html):
    """International caps: list of (date "YYYY-MM-DD", goals).

    The redesigned site lists caps per year only. Each cap of year Y is dated
    Y-07-01, so a caller counting caps before a season start (1 July) counts
    every earlier year whole and none of the season's own calendar year - the
    January-June caps of that one year are lost. Youth sides (U17, U21,
    Olympic) are not senior caps and are left out; the year's goals ride on
    its first cap."""
    if is_text(html):
        out = []
        for c in _lines(html, "cap"):
            year, team, caps, goals = (c + [""] * 4)[:4]
            if re.search(r"\bU-?\d{2}\b|Olympic", team) or not year.isdigit():
                continue
            n, g = _num(caps) or 0, _num(goals) or 0
            out.extend(("%s-07-01" % year, g if i == 0 else 0) for i in range(n))
        return out
    start = html.find('<table class="table countries matches')
    if start < 0:
        return []
    end = html.index("</table>", start)
    block = html[start:end]
    rows = re.findall(r"<tr[^>]*itemtype=\"http://schema.org/SportsMatch\">(.*?)</tr>", block, re.S)
    out = []
    for r in rows:
        d_m = re.search(r'itemprop="startDate"[^>]*>\s*<a[^>]*>([\d-]+)</a>', r)
        goals = re.findall(r'class="stats" data-order="(\d+)">', r)
        if d_m:
            out.append((d_m.group(1), int(goals[0]) if goals else 0))
    return out


def height(html):
    """Height in cm from the profile ("1.77m"), or None."""
    if is_text(html):
        # the extractor writes the number as the page's text has it: 1.70 reads "1.7"
        m = re.search(r"(\d)[.,](\d{1,2})", _field(html, "height"))
        return int(m.group(1)) * 100 + int(m.group(2).ljust(2, "0")) if m else (_num(_field(html, "height")) or None)
    m = re.search(r'itemprop="height">\s*(\d)[.,](\d{2})\s*m', html)
    return int(m.group(1)) * 100 + int(m.group(2)) if m else None
