# CLAUDE.md — FMPT Legends Database (FM editor tooling) — v3

Guidance for Claude Code on this **personal** project (unrelated to any work
repo; no work conventions apply). Reference document — read top to bottom when
resuming. **Start with `HANDOFF.md`** (where the work stands, what is next),
then §2 (how the user wants the work done) and §5j (the per-country FM27 run).
`README.md` has every command, for running the pipeline by hand.

## Who you are working with (check this first)

Two people work on this repo, each with their own Claude Code. **Run
`git config user.name` and `git config user.email` at the start of a session.**

- **Domingos Costa** (`domingosc6`): the owner. "The user" everywhere in this
  file, in `HANDOFF.md` and in the decisions files means Domingos.
- **Anyone else is the collaborator**, a friend of Domingos who joined in
  December 2026. Read `COLLABORATING.md` and follow its "For Claude" section
  before doing anything. The working style in §2 applies to them too, with the
  differences listed there.
- **No identity set, or you cannot tell: ask.** Never set it to Domingos by default.

`CLAUDE.local.md` (gitignored, loaded automatically) holds what is personal to
one machine: who is at the keyboard, paths, spreadsheet links.

## 0. Repository layout

This folder is the git repo **`domingosc6/fmpt-players-creator`** (PUBLIC since
2026-11-12 and pinned on the user's GitHub profile as a portfolio piece - never
commit secrets or private data; the user's personal GitHub account, branch `main`). `README.md` describes every
script; this section is what Claude needs to work in it.

| folder | what it is |
|---|---|
| `scripts/` | the edition converter and its helpers (§3); `checks/` is the promotion gate, `batch/` the batch runner; `fm27_*.py` the FM27 work (§5g-§5j) |
| `creator/` | Legends Creator: creates and fixes legends from a sheet (FM26, or FM27 with `--target-season 2026`). Rules in `creator/PLAN.md` |
| `legends/` | FM27 state, tracked: `fm27_status.csv`, `players_index.csv`, `part2_delete_later.json`, the user's per-country `<country>_decisions.json` / `<country>_name_aliases.json`, `club_aliases.json` |
| `placements/` | club/slot proposals per sheet player; `santa_clara/` is the same pipeline for one sheet |
| `comparativo/` | club fields (stadium, morale, training, youth, finances) for the Comparativo sheet, read from FM26's database; layouts in the script header |

**In git:** code, docs, `creator/` configs and input sheets, and
`creator/ids.json` (the ledger of every created id - one copy only, never
regenerate it). **On disk only** (`.gitignore`): the `FM 18/24/26 XML Files/`
data, `scripts/archive/` (frozen versions), `scripts/probes/` (one-off
investigations), the caches (`creator/cache/`, `scripts/fm_names_cache.json`,
`placements/nft_cache/`), run outputs (`creator/out/`, `placements/*.json`,
`placements/xlsx/`), `work/`, and the packaged `Legends Creator/` + its zip
(rebuilt by `creator/make_package.py`). Outside the repo, next to it:
`../fm_26_xml_files/` (FM26 sources of the FM27 conversion) and
`../FM 27 converted files/` (the FM27 files; `old/` = unfixed copies, never
write there; `backup/` = copies taken before a Part 2 write).

- **Scripts that the pipeline depends on live in `scripts/`, never only in
  `work/`** (gitignored). The user wants to rerun everything by hand from
  `README.md`; a one-off may start in `work/`, but once it is a step of the
  pipeline it moves to `scripts/` with a `__file__`-based ROOT and a usage line
  in its docstring (done 2026-12-10 for `fm27_purple.py`, `fm27_probe_cut.py`,
  `fm27_comparativo_rows.py`, `fm27_comparativo_reqs.py`, `xlsx_to_dump.py`,
  `pfs_to_csv.py`).
- **Spreadsheet ids and other private data stay out of git** (public repo): they
  live in `work/` (`work/squad_sheet_ids.json`), in `CLAUDE.local.md` and in
  Claude's memory (which is per person: the collaborator's Claude has none of it).

- **Scripts run from any directory, in any folder.** The FM27 and FM26 files are found
  by `scripts/paths.py` (next to the repo, or `FM27_FILES_DIR` / `FM26_FILES_DIR`);
  `tests/test_paths.py` fails on a personal folder in a script. Each script finds the
  repo's data from its own location (`__file__`); paths given as arguments are relative to the
  caller's cwd. Keep it that way: never hardcode `/Users/...` or
  `~/Documents/FMPT-Legends`, and never write scratch files to a session's job
  directory - shared intermediates go in `work/` at the repo root.
- **FM26's people table** comes from `build.people_db()` (`creator/build.py`,
  cached in `creator/cache/fm26_basic_people_db.bin`), not a copy.
- **The FM26 Editor install and zstd go through `creator/fm26_install.py`**:
  `db_dir()` (any Steam library on macOS/Windows, `FM26_EDITOR_DIR` overrides),
  `decompress()` (built-in zstd on 3.14, the `zstd` command on 3.9) and
  `zstd_python()` (the interpreter a `--build` runs under). Never hardcode the
  Steam path or `/opt/homebrew/bin/python3` again. The user runs on macOS and
  Windows.
- **`creator/ids.json` is synced through git** between computers: pull before
  creating players, commit + push after. The `Legends Creator/` package is
  retired as the place to run from (its ledger was merged into the repo on
  2026-10-23).
- **Git:** commit as the person at the keyboard, never as the other one. On
  Domingos' machines that is `Domingos Costa
  <30902660+domingosc6@users.noreply.github.com>` (set in the repo's config), and
  the rest of this point is about those machines only. The global Jira-ticket commit hook is switched
  off here (`core.hooksPath = .git/hooks`). `git push` works as is; any `gh`
  command must run as `env -u GITHUB_TOKEN gh ...`, or it acts as the work
  account and cannot see the repo. Commit or push only when the user asks.

## 1. The project

**FMPT Legends** is a Football Manager editor database (FM Portugal community
project) that recreates football legends, each "transported" from their
subjective prime season into a target game season. A legend's own career history
is shifted by a per-player offset so it lines up with the target.

### Design rules
- **Prime-season anchoring, per player.** Each legend is placed at their prime;
  their history is internally consistent, but **not across players** — two
  legends' "2022/23 at Barcelona" can mean different real seasons. Never "fix"
  cross-player inconsistency.
- **One instance per legend** (FM forbids duplicates). Club assignment priority:
  a) years at club, b) goals/individual honours there, c) trophies won there,
  d) importance to that club's All-Star XI.
- **Squad cap 30** per club; weak clubs also get All-Star squads for balance.
- **Leagues** rebuilt on historical first-division presence; continental
  qualification by presence, current coefficients kept.
- Calendar-year leagues (Argentina, Brazil) keep 1/1 joins & 31/12 leaves;
  European leagues use 1/7 / 30/6.

### Six change categories
Every person is one of these; the changeset shape differs:
1. **Current player at his current club** — in-place edits on a real DBID.
2. **Current player moved to another club** — edits + contract/transfer + often
   `lsop=2` deletes of post-prime clubs.
3. **Ex-player in the DB as staff** — `Ptyp` 1→2 (non-player→player), delete the
   `PErt` retirement, restore playing attributes, de-age.
4. **Player not in the DB** — full creation: `ADDR` registry record + all fields.
5. **Coach in the DB** — in-place edits.
6. **Coach not in the DB** — new non-player record (`ADDR` with `dcty=1`).

Categories 1/2/3/5 target real DBIDs; 4/6 are self-contained.

### Soft-delete of surplus players
A current player who fits no squad is removed by **adding a backdated `PErt`
retirement** (e.g. `30/6/2020`) — at game start he's long retired and gone,
record preserved for future editions. Report any person with a `PErt` addition.

## 2. Claude's role

- **Role 1 (primary): edition/season conversion.** Shift an old profile file to a
  target season using `convert_edition.py` (see §3). This is the main deliverable
  — files run to the thousands.
- **Role 2 (later): skeleton generation.** Build new-player XML from a spec (name,
  DOB, club, career), which the user fills with attributes. Do not start unasked.

### Working style
- Conversation in **English**, even when source material is Portuguese. Text
  written in the user's voice (sheet notes, commit messages, docs): plain prose,
  no emojis.
- **Trial on one country first**, give the user named examples per kind of fix
  to check in the editor (a probe file: `scripts/fm27_probe_cut.py`), and only
  then run the rest. Biggest countries first.
- **After the user reports issues, ask about the doubtful cases** (with
  AskUserQuestion, always leaving room for "something else / more info") before
  writing to a file or a sheet. Never decide a borderline pairing, drop or move
  alone.
- **Never check players on Wikidata, and ask before looking up a player's original data**
  (real birth date, real career) in any outside source (user, 2026-12-17): list who and
  what is missing, and wait for the answer.
- **Doubtful records are held, never removed or moved**: status orange, listed
  per country in the report.
- **Histories are REBUILT, never patched** (build in memory from the changes and
  the database, then Clear and rewrite). Fixes go into the converted files in
  place, the unfixed copy is kept.
- **Ask for a probe file** (`C:\DBC\FMPT\probe_file.xml`, saved by the user
  from the editor) instead of guessing a property code or a byte layout.
- **Never run two writers of the shared state at once**: the creator,
  `fm27_purple.py`, `fm27_fix.py`, Part 2 and the Comparativo builders all touch
  `creator/ids.json` and the names cache. Run them one after another.
- **Long runs go in the background** with `FMPT_QUIET=1`, and one progress line
  per player otherwise (`scripts/progress.py`).
- **Python on Windows**: `py -X utf8 ...`. Browser work goes through the user's
  own Chrome (Claude in Chrome), never the built-in pane.
- **Commit only when asked**; push `creator/ids.json` after minting ids.
- **Tests (`tests/`, README "Tests").** Run the rules layer
  (`py -X utf8 -m pytest -m "not data and not slow"`) after any change to a script; it
  also runs as the pre-commit hook. A rule the user settles gets a test in the same
  change, a decision on a named legend a row in `tests/test_golden.py`. Run the `slow`
  layer after a country run, never while a writer is running. A failing test is a
  finding to report, not something to relax.
- **Always ASK before shifting managers/staff** (`--shift-staff`).
- **Flag anything unfamiliar** in a new file rather than guessing.
- Don't over-build; the user drives scope.
- DBIDs are **not** names — never claim a club/nation name from an ID; it comes
  from a user mapping or is labelled inference.

### Hard rules and what enforces them

These rules are checked by the machine as well as written here. A block or a
question from one of them is the rule working: say which rule stopped you, and
never look for a way round it. Hooks live in `.claude/hooks/guard.py` (wired in
`.claude/settings.json`); the tests run in the pre-commit hook and in CI.

- Never skip the pre-commit tests with `--no-verify` (hook).
- Commit or push only when the user asked (asks first: permission rule and hook).
- Commit as the person at the keyboard, and never set Domingos' identity on someone
  else's machine (session-start hook shows the identity; changing it asks first).
- On Domingos' machines `gh` runs as `env -u GITHUB_TOKEN gh` (hook).
- Nothing private in git: no spreadsheet or Drive ids, emails, FM data or `work/`
  files (`tests/test_repo_hygiene.py`). One exception (user, 2026-12-23): the main XML
  files of each edition in `archive/fmpt-legends-xml.zip`, AES encrypted, built by
  `scripts/xml_archive.py`. The user types the password; never ask for it, store it or
  put it in a command. The test refuses any other archive and an unencrypted entry.
- `creator/ids.json` only grows and is never edited by hand; `legends/fm27_status.csv`
  and `legends/players_index.csv` are generated and never edited by hand (permission
  deny rules; the ledger test in `tests/test_repo_hygiene.py`).
- Pull before a run that can mint ids, and push `creator/ids.json` right after (hook
  asks when behind `origin`; the stop hook warns when the ledger is not pushed).
- Never write into `FM 27 converted files/old` (hook; `paths.refuse_old` in `fm27_fix`).
- Never edit the frozen converters in `scripts/archive/` (permission deny rule).
- One writer of the shared state at a time, and no slow tests while one runs (each
  writer takes `scripts/writer_lock.py`; the slow tests skip while it is held).
- Never rerun `fm27_part2.py plan` or `xml` (the script refuses without `--rerun`,
  and the hook asks).
- Never rerun `fm27_fix.py`, `fm27_purple.py` or `fm27_finish.py` on a country unless
  asked (hook asks).
- Always ask before `--shift-staff` (hook asks).
- Never send a basic filter with `sortSpecs`, and never copy-paste into the
  Comparativo Staff tab (hook; the Staff tab id is in `work/claude_guards.json`).
- Never check players on Wikidata (permission deny rule and hook).
- Browser work goes through Claude in Chrome, never the built-in pane (deny rule in
  `.claude/settings.local.json`, Domingos' machines).
- Run the rules tests after changing a script, and report a failing test instead of
  relaxing it (hook runs them after every edit under `scripts/`, `creator/`, `tests/`).
- No emojis in commit messages (`scripts/commit-msg` hook).
- No hardcoded Steam path or Homebrew Python outside `creator/fm26_install.py`
  (`tests/test_repo_hygiene.py`).

## 3. The converter — `scripts/convert_edition.py`

Frozen copies live in `scripts/archive/` (on disk, not in git); the latest is
`*_v32.py`, which produced the current files. The history: `convert_edition_v1_backup.py` (v1), `convert_edition_v2.py` (v2,
conversion of cumulative files) `convert_edition_v3.py` + `clean_import_v3.py`
(v3, conversion + career rebuild) `convert_edition_v4.py` +
`clean_import_v4.py` (v4: v3 + dead-weight removal, fee re-attachment, whole-row
snapshot materialisation, leap-day clamp) and **`convert_edition_v5.py` +
`clean_import_v5.py` (v5, 2026-09-03: adds `--rebuild-real-history`, the shift
model for REAL database records), `convert_edition_v6.py` + `clean_import_v6.py`
+ `fm_names_v1.py` (v6, 2026-09-04: real-record rebuild accepted, Clear and
rewrite, spells derived from the career, `--names`), `convert_edition_v7.py`
+ `clean_import_v7.py` (v7, 2026-09-05: dates of birth repaired, impossible years
never shifted - see below) and **`convert_edition_v9.py` + `clean_import_v9.py`
+ `fm_names_v2.py` (v9, 2026-09-07: season calendars per nation, so a
calendar-year league gets 1/1 - 31/12 derived dates, and leagues whose calendar has
MOVED are excluded and reported instead - see §5f. `fm_names` now stores each
club's nation; entries written by an older build are re-fetched once)**.
Do not edit the frozen copies; branch from them.

```
convert_edition.py INPUT OUTPUT (--offset N | --target-season YEAR)
                   [--shift-staff] [--flag-year-only] [--report FILE.md]
                   [--continuations current|none|all]
```
- **`--report FILE.md`** — the explanations file: spread, multi-id people, anomalies,
  anchorless list, ambiguous links, staff, non-person tables, year-only rows, and
  the date-of-birth sections (corrected / refused by the guard / never edited /
  still wrong), dates the editor cannot read, and the **season calendars** section
  (§5f: the calendar each nation got, the derived dates written, and every nation
  where the author's own dates disagree with the table).
  Standard run: `--target-season 2025 --flag-year-only --rebuild-careers
  --drop-retired-adaptations --rebuild-real-history --names --report <file>.md`.
  Write it to `FM 26 XML Files/explanations/`, the XML to `FM 26 XML Files/converted_xmls/`,
  named `FMPT Legends - <Country> - target2025 - clean.*`. **Only the `- clean`
  files are for import**; superseded conversions live in the `old/` subfolder of
  each output directory (moved there 2026-09-03) - never import from `old/`.
- **`--continuations`** — see §5b. Default `current`.
- **`--offset N`** — add N years to every person, uniformly. Use when the whole
  file shares one vintage.
- **`--target-season YEAR`** — "make every player current for season YEAR/(YEAR+1)"
  (label year, e.g. `2025` for 25/26). Computes a **per-player** offset from each
  player's last-season anchor, so a **mixed-vintage** file (FM17…21) all lands on
  the same target. Prints the offset spread and flags anomalies. **Prefer this**
  for anything possibly mixed.
- **`--shift-staff`** — also shift managers/staff, by the **majority** player
  offset (managers have no reliable anchor). Off by default (staff left intact).
- **Left unshifted in target mode** (and listed in the report): staff, anchorless
  people that carry dates, anomalies (anchor in the future or > 12 years before
  the target — real records whose old history was edited). No majority fallback
  for players: the user prefers an unshifted record over a guessed offset.
- **`--flag-year-only`** — write the list of rows that won't round-trip (see §6)
  to `OUTPUT.year-only.txt`.

**Leap day**: adding years to 29 February clamps the day to the 28th when the
target year is not a leap year — the editor rejects the impossible date and
shows a blank (Denis Law's 29/2 leave date). Applies to every shifted date.

**Shifts** (people = table 1 only): `Pdob`, contract dates (`Pcjd`/`Pcex`/`Pcsd`/
`PCNj`), loan dates (`PLsd`/`PLed`), and grids `Plhs`/`Pnph`/`PPsT`.
**Untouched:** non-person records (clubs = table 3), `PErt` retirements, `Pacl`
honours, `odvl` scalars, non-date integers, sentinel years 1900/2100, and **any
year below 1000** — FM writes an unset date as year 0 (Paredes' Reggina spell)
and the author's own typos have lost a digit (198, 201, 209). Shifting one only
produces a different date the editor cannot read; they are listed in the report
and never repaired, because nothing says which digit he dropped.

### Join and leave dates on a rebuilt career (v7)
Fixing a career is three steps, in this order: **shift the playing history, shift
the non-playing history, then fill in the rows' missing join and leave dates.**

The author leaves most CREATED careers with no date on the rows at all
(Di Gennaro). The **club-spells grid is the source of truth** for them, and it has
to be REPLAYED to be read (`replay_spells`) — a created player builds his spells on
blank rows, so no snapshot ever names the club and the last-value reading real
records use sees nothing. Runs and spells are paired in order at each club, and a
date is only taken when it lands inside the run (his spells can lag his career
relabelling by an edition: Platini's Nancy B spell reads 2018 against a 2012 row).

His grid is **all or nothing per player**: one date out of step forfeits the lot.
Taking the ones that happen to fit and deriving the rest is worse than deriving
them all — Thuram's Parma spell is a year behind his Parma rows, and the mixture
left Monaco leaving in 2022 against a Parma joining in 2023, a hole neither source
implies.

Taking his dates is what puts 1/1 and 31/12 on a calendar-year league and a real
date on a mid-season move — neither is derivable from the career (Elkjaer joined
Koln 1/1/2018 and Lokeren 6/2/2019). Where no spell answers, the dates are derived
from the runs as a real record's are: first row of the run carries the join, last
one the leave, a loan nests inside the parent spell without breaking it. A B team
counts as its parent club, so the first-team row can carry a join date from the
season the player entered the reserves (Thuram, AS Monaco 2 in 2016).

A one-day gap between a leave and the next join is CORRECT and not to be
smoothed: the season ends 30 June and the next begins 1 July. A mid-season
transfer the author never dated leaves a row joined and left the same day (81 of
7489 rows in Italy); nothing in the file says otherwise.

**Real records are untouched by this** — their spells are derived FROM the career,
so both grids already agree and reading one back into the other would be circular.
Every run there already has a join on its first row and a leave on its last.

### Continuation ids and the created-career rebuild (v7)
A linked id with no `ADDR` is a **continuation** of the created record unless it
flips person type or its `Pdob` `odvl` is a BIRTHDAY the record never had. The
test is the **day and month**, not the whole date: the author bumps the year
edition after edition and the chain has holes (Platini's FM19 id cites 1989, a
year no pass in the file wrote), while a genuinely different person does not
share a birthday. Getting this wrong is not a missing edit — the excluded ops
survive into the output and run AFTER the rebuild's Clear, relabelling the rows
it just wrote and duplicating others. 14 of 15 Italy exclusions were this bug.

### Dates of birth (v7)
The author moves the date of birth and the career in separate passes and they
drift apart, so a legend can be transported with the wrong age. Two repairs, and
neither guesses:
- **A real database record** was rebuilt from its REAL years, and its real date of
  birth is in the file too — the FIRST `Pdob` op's `odvl` is the untouched
  database value. So the date belongs at that value plus the same career shift.
  Applied only where a real career was actually read (not a stub under 3 rows,
  not a career the author typed after his own Clear).
- **A created player** has no real anchor. What is his is the span he was given
  (career last year minus year of birth) — a property of the PLAYER, restated
  every time the author relabels. The span he states MOST OFTEN is the one he
  means; a single pass that disagrees is the slip. Ties go to the build that
  created the record, where he typed career and age together (Platini: 28 at
  FM17, 27 at FM19, and 28 is the real one).

The correction is written onto the last `Pdob` op of **every** id the person has —
which id the editor resolves is not knowable here (Maldini's last word sits on an
id that never applies). The age at his first senior season is the **guard**: a
computed date that puts a child in a league game means the career was misread, so
nothing is written and the record goes on the by-hand list.

A record whose date of birth the author never touched at all cannot be computed —
no `Pdob` op means no `odvl`, and the FM reference index carries no dates of
birth. The report lists those with the exact number of years to add by hand.

Edition ↔ season: FM YY's current season is `(YY-1)/YY`, label year `2000+YY-1`
(FM24 → 23/24 → 2023; FM26 → 25/26 → 2025). So FM24→FM26 current = **+2**; to
prep NEXT season add one more. `--target-season 2025` = "everyone current for
25/26".

**Validate a conversion** by diffing against source: every shiftable date/year
moved by the right offset, nothing missed/doubled, `odvl`/clubs/`PErt`/`Pacl`
unchanged, and (target mode) each person shifted by their own computed offset.

## 4. File format reference

`.fmf` files are proprietary binary — inspect only (`strings`, zlib). All work is
on the **XML** export. An export is one `<record>` with header fields (`version`,
`svvs`, `EdBr`, `EdDt`) and a `<list id="db_changes">` of change records.

### Change record
```xml
<record>
  <integer id="database_table_type" value="1"/>   <!-- 1=people, 3=clubs, 55=added-records registry -->
  <large id="db_unique_id" value="…"/>             <!-- target record -->
  <unsigned id="property" value="…"/>              <!-- FourCC packed in a uint -->
  <… id="new_value" …/>                            <!-- typed: string/integer/date/boolean/record/null -->
  <integer id="version" .../>
  <integer id="db_random_id" .../>
  <… id="odvl" …/>                                 <!-- pre-change old value; never shift -->
</record>
```
- **Property IDs are FourCC** (4 ASCII chars big-endian in a uint). Decode:
  `printf '%08x' N | xxd -r -p`.
- **New record**: a table-55 change with property `ADDR`, whose `new_value` nests
  the new table type, `dcty` (**2=player, 1=non-player**) and a fresh
  `db_unique_id`; all later changes reference that ID. One table-55 record can
  carry several ADDR changes.
- **Staff→player** on an existing record: `Ptyp` 1→2, paired with deleting the
  `PErt` retirement row.
- **Reference values** (club/nation/city/competition) = nested records with a
  `large` internal ID + an integer `DBID`. DBIDs are opaque (no names in XML).

### Key FourCCs
| Person (P) | | Non-player (N) | | Grid columns |
|---|---|---|---|---|
| `Pfna`/`Psna`/`Pfln` name | `Pdob` DOB | `Ncra`/`Npta` current/potential ability (0–200) | `year` (col `2036687218`) |
| `PCAB`/`PPAB` CA/PA (0–200) | `Pcbi`/`Pnti` city/nation | `Ncrr`/`Nwrr`/`Nhmr` reputations | `join`(`1785686382`)/`leave`(`1818583414`)/`left`(`1818584692`) |
| `PCRP`/`PHRP`/`PWRP` reputations | `Phes` height | `ND**` staff attributes | `apps`(`1634758771`)/`gols`(`1735355507`) |
| `Pcti` contract club | `Pcjd`/`Pcex`/`Pcsd`/`PCNj` contract dates | | `tjob` (5=manager, 11=player, 12=player-coach) |
| `PLsd`/`PLed` loan start/end | `Psnu` shirt number; `Pskt` skin tone (code, editor shows +1) | | |
| `PD**` player attributes (1–20) | `PM**` preferred moves | | |
| `Plhs` playing history | `Pnph` club spells / non-playing history | | |
| `PPsT` previous clubs | `Pacl` honours/achievements | | |
| `PErt` retirements | `Ptyp` person type (1/2) | | |
| `Piap`/`Pigl` intl caps/goals | `Ppro`/`Ptem`/`Pspo`/`Ploy`/`Ppre` personality | | |

Scale note: `PD**` player attributes are 1–20; CA/PA and reputations (P and N)
are 0–200. Prefer a CA/PA/reputation reading for ~200-valued N fields before
assuming a coaching attribute.

### History grids (`Plhs`/`Pnph`/`PPsT`) — cell-edit replay
Grids are sequential cell ops, matched to rows by their `olvl` snapshot:
- `lsop`: **0** insert blank row, **1** set one cell (`id`=column, `value`=new),
  **2** delete a row, **3** CLEAR the whole grid (the editor's Clear button; the
  author then retypes the career — Phil Neal FM24), **4** duplicate a row.
- Column FourCCs: `year`, `yror`, `join`, `leave`/`left`, `apps`, `gols`, `ytht`
  (youth flag), `team`, `divi`/`competition`, `tjob`.
- `olvl` carries the target row's prior state (year, dates, apps, gols, club…).
  `odvl` = the scalar old value (top-level fields).

### Dates: precise vs year-only
- **Precise**: `day=1 month=7 year=1992` = an exact date.
- **Year-only** (`day=0 month=0 year=2006`) = a season with no exact day; stored
  internally as a `1/1/1901` marker + the season year. **Shift its year like any
  other**, but see the round-trip limitation in §6.
- `1/1/1900` = empty/null date.

### Anchor season: empty vs filled last playing-history row
The season a player is anchored to is read from the LAST (max-year) `Plhs` row's
FINAL apps/goals:
- **Empty** (apps/goals cleared or never set) at year Y → current season
  `Y/(Y+1)`, current year **Y**. (Authored by issuing apps/goals CLEAR ops,
  `val=None`, on that row.)
- **Filled** (apps/goals >0, not later cleared) at year Y → prepared for the NEXT
  season, current year **Y+1**.

So two players ending at the same year can need different offsets to reach one
target. **Reliable signal = the LAST apps/goals op on the max-year row** (CLEAR →
empty; positive → filled). Do **not** read apps/goals from `olvl` — it shows the
pre-clear numbers and yields false "filled" positives.

## 5. The core rule — ordered-produced (history grid shifting)

Grid ops carry no row index; the editor finds the row by matching the op's `olvl`
against the state a prior op produced. `olvl` holds two kinds of reference needing
opposite treatment on a shift:
- **First-touch / real-DB refs** — the first op to touch a row cites its real DB
  values (edition-absolute; season labels never renumber across editions).
  **Leave unshifted.** Includes every `lsop=2` delete (they run first).
- **Chain refs** — a later op cites a value an earlier op already wrote. **Shift**,
  or the editor finds no row and silently drops the op.

**The rule:** per grid, keep a `produced` set of the SOURCE year/date values
written by prior `lsop=1` set ops. Shift an `olvl` year/date iff it is in
`produced`; then shift the op's own `new_value` and add its pre-shift value to
`produced`. Sentinels never shift. Ordering (not value range) disambiguates —
for a small offset real and target years overlap, but a first-touch/delete refs
a value *before* any op produces it. This unifies created and existing records.

## 5b. Cumulative files — one person, several record ids (v2)

A file re-saved edition after edition keeps every edit ever made (builds FM15…
FM24 in one file; the `version` integer on each change is the authoring editor
build: 2281 FM15, 2380–2382 FM16, 2469 FM17, 2637/2640 FM18, 2768/2773 FM19, 2961
FM20, 3032/3035 FM21, 3569 FM24). On load the editor maps each created record to
a **session id**; edits made then are saved under that id with **no ADDR** — a
"continuation id". The same legend can therefore sit under several ids, and may
also have been edited on a real DB record in one edition and recreated in another
(the duplicate names). Club refs also change kind: old editors store the integer
DBID (`Ttea 1687`), FM24 the `large` unique id — same club, never comparable.

**Identity linking.** Ids are unioned when an id's `olvl`/`odvl` snapshots that
match none of its own rows match another id's **current** state on ≥ 2
independent points (a season row with apps/goals, a club spell with both dates,
the exact previous `Pdob`) — or a clear winner (2× the runner-up). Created ids
never cite anyone. Club-only / year-only rows are too common (teammates) to link
on; contract dates likewise. Over-linking is the failure mode to watch: check
the report has no component with two different names (known duplicates aside).

**Live vs dead — resolved 2026-09-03.** Continuation ids are NOT dead. Editor
grids (England: Alan Smith, Bonds, Williams) show ops from every edition landing
or missing *individually*: the editor resolves each op's `olvl` to the FIRST row
that fits, so a relabel sequence "row reading (2016,0,0) → 2015, → 2014, …" hits
the same row repeatedly while the copies stay as identical junk rows, later ops
miss, and 1900 scratch rows survive. Kempes/Puchades "showing FM17" was such a
miss, not a dead id. Default `--continuations all`: anchor from every id of the
person = the literal-replay state the cleaner rebuilds from.

**Anchor from a relabelled row.** A later edition renumbers seasons via `year`
sets whose `olvl` carries the row's apps/goals; when no apps/goals op follows on
the max-year row, filled-ness is read from that snapshot.

## 5b2. Removing adapted retired-player records — `--drop-retired-adaptations`

Removed (every change on the id): existing records (no ADDR) adapted from an FM
retired-player entry — `Ptyp` old value **5**, or an EMPTY old date of birth on a
record that had a name (the retired-players table has no DOB and is already
player-typed: Hansen) — and **created shells** whose only changes are names and biography bits
(Rowley; their ADDR entry goes too; a created referee with `O***` attributes is
not a shell). England: 76 + 6 + 6 records / ~8.6k changes; Spain: 36 + 5 + 5. NOT removed, by decision: staff→player
adaptations (`Ptyp` 1→2, 233 in England) even when a created twin exists — the
staff record may resurface and then needs a manual edit; and same-name created
pairs (Moncur). Tom Finney / Tommy Finney are two players. Done before identity linking, so these records can no
longer fuse with created ones. Listed in the report.

## 5c. Career rebuild — `convert_edition.py --rebuild-careers` (created players)

Library in `clean_import.py` (replay / clean / emit); **run it through the
converter**, never standalone on a converted file (the standalone CLI re-links
ids on shifted values and grouped Shilton/Collins differently → leftover passes
applied on top of fresh rows, careers 1–2 seasons short; 2026-09-03 incident).
For each created player (ADDR `dcty=2`, not staff) the converter replays every
`Plhs` op of every linked id literally on the SOURCE (first-match; unmatched op
lost, no phantom rows), applies the rules — drop 1900/2100 rows; drop exact
duplicates (year, club, apps, goals); FLAG same year+club with different stats;
FLAG gaps; youth flag on EMPTY seasons at age ≤ 18 — **empty = no apps/goals
recorded (blank), a recorded 0/0 is a real season**; blank and 0 look alike in
snapshots (FM24 writes 0, older editors null) so matching treats them alike while
values keep the distinction — reads the **anchor from the rebuilt rows** (max year, filled → +1), REMOVES all old `Plhs` ops of the person
and writes one fresh sequence under the primary id, already shifted: insert row,
fill every cell, next row, ascending years, no dups, no relabels. Index- and
snapshot-matching agree, so the grid is exactly what is emitted. **Real DB records linked into a created person are left out of the rebuild**
(a member id with a `Ptyp` flip, or a `Pdob` old value the chain never produced,
acts on another database object — Mito, Portugal, was fused with an unrelated
player's rows). Their ops stay in the file and are shifted as before.
**Which earlier passes did the editor apply?** Unknowable directly; the author's
LAST pass cites the states he saw. `replay_best` tries every subset of the
intermediate passes and keeps the one under which most ops of the last pass
match (Tommy Smith: his FM18 renumbering never showed in FM24; the FM24 rework
cites FM16 states). **The saving editor's pass is trusted**: an unmatched set-op
of that pass materialises the row it cites WHOLE from the raw `olvl` — division,
youth/loan flags, order and dates included, not just year/apps/goals/club (John
Barnes lost every division that way), and rows that
pass never touched are dropped when the author retyped the same club/apps/goals
elsewhere (his view was the editor's scramble; club compared kind-agnostically).
**Doubled op lists** (whole first pass repeated verbatim, 33 England players e.g.
Hollins/Wise/Osgood/Harris/McCreadie): the repeat is dropped. **Deletes**: a
`lsop=2` is ignored when a LATER set-op of the person cites exactly the deleted
state — the author still saw that row (Hollins' FM17 deletes vs his FM18
relabels); otherwise it applies (Rowley's FM17 deletes of Bournemouth, Banks). **Transfer fees** are re-attached after the rebuild, not carried on rows: a fee
op cites the row as the author saw it and row states drift under first-match
replay (Ferdinand's fees landed twice and on a loan row). What the statement
says reliably is the CLUB, plus the author's FINAL figure when he retyped a
mistyped fee (Diouf, Muamba). Each fee then sits on the LAST season of that
club's spell = the season he left; a loan spell elsewhere does not split the
parent spell and a loan row never carries a fee; a club with several spells
takes the fee on the spell whose last season matches the statement's apps/goals,
else the one covering its year, else the last. A fee for a club absent from the
career is FLAGged, not placed (6 in England, 1 in Spain). **Loans**: a loan row
and a permanent row at the same club in one season are legitimate (Bentley:
Arsenal 1, Blackburn loan 2, Blackburn 3), not a duplicate. Transfer
seasons (two rows, same year, different clubs) are kept **with their row order**
(`yror`, FourCC 2037542770: 1 = first spell, 2 = second); rows left unset take
the smallest free numbers, the spell with a leaving date first. **Club and
competition references**: the VALUE keeps every part the source had (FM24: `large
Ttea` + `integer DBID`), the SNAPSHOT keeps only the key (`Ttea` / `competition`)
— a DBID inside a snapshot makes every later op on the row miss (Grobbelaar).
Cells carried: year, order, apps, goals, youth, **on-loan (`onln`
1869507694), transfer fee (`cash` 1667330920)**, join/leaving, club, division —
written stats/flags/dates first, club and division LAST, so a club
unknown to the target DB (Durban City is not in FM26) loses only those two cells. England: 450 players,
28,462 ops → 24,816; every rebuilt career ends 2024-filled or 2025-empty.
**A row with a club but no division is usually intentional** — an unknown
early-20th-century club, or a team whose competition is not in the database
(Keenor, Heron, Waddle, Barnes at Sudbury; 82 rows in England, 76 Spain, 4
Portugal): do not chase these. Validated in FM26 by the user: Banks, Bonds,
Williams, A. Smith, Grobbelaar, Collins, Shilton, Wright, Cunningham, Hollins,
Wise, Osgood, Harris, McCreadie, Neal, Keller, Riise, T. Smith, Hansen, Bentley,
Ferdinand, Townsend, A. Wright, Rowley, Barnes, Law, Bento, Coelho, Mito.
Output naming: `… - target2025 - clean.xml` / `.md`. Out of scope: existing DB
records, staff, `Pnph`.

## 5d. Club spells (`Pnph`, the editor's "Non Playing History") - NOT rebuilt yet

One row per stay at a club: club, date joined, date left, job. Only year-shifted
so far (the leap-day clamp applies). **Most players are already correct** - the
user verified Denis Law, Bentley, Trautmann, Woodcock, McDonald, Pallister,
A. Smith, Waddle, Ginola, Diouf. Audit script: `scripts/probes/audit_club_spells.py` (writes
`FM 26 XML Files/explanations/club-spells audit.md`). Everything it finds is a
SOURCE error carried over faithfully, in three classes:
- **more than one open-ended spell** - one open spell is the current club and
  loans nested inside it are normal; a second one means a missing leave date
  (Ferdinand's West Ham). England 24, Spain 0, Portugal 0.
- **a leave date no spell begins on** (allowing the normal one-day gap, 30/6 to
  1/7 and 31/12 to 1/1) - a typo, e.g. Ferdinand's Leeds date one year early.
  England 40, Spain 106, Portugal 17.
- **two spells at one club that overlap or touch** - one spell split in two or a
  duplicated row (Alan Wright's two Blackburn spells, Des Walker's two identical
  Forest rows). Fix by hand. England 47, Spain 4, Portugal 2.
Plus the class that is INVISIBLE in the file: a club missing from the FM26
database (Durban City, Grobbelaar) resolves to nothing and the date ops citing it
then miss, so the row goes blank. Only the target database reveals these; in
England only Grobbelaar references Durban.

Checks deliberately NOT made: "a club in the playing history with no spell" -
the editor does not require a spell per club and every case checked was correct.
Also note this audit replays the grid with the same first-match rule as the
rebuild, which is an APPROXIMATION of the editor: only 1/1/1900 means an empty
date, other 1900 dates are real scratch values later ops cite (Trautmann).

Also deferred: a playing-history row with no join/leave date where the spell has
them (McDonald at Oxford, Ginola) - source omission, "really really later".

## 5e. Real database records - `--rebuild-real-history` (Clear and rewrite)

Real records (no ADDR) are legends adapted from someone already in the FM
database, almost always a NON-player (`Ptyp` old value 1, 3 or 5).

**Why they need rewriting, not patching.** The record itself resolves - Rooney's
DOB and club do change in FM26 - but every GRID op fails, because an `olvl`
snapshot must be a COMPLETE, EXACT image of the row as the TARGET database holds
it. Proved by experiment (`TEST - row matching probe.xml`): correcting one
malformed field made a delete land, while removing a field or sending a minimal
snapshot failed, and rewriting a club to the FM24 long id failed too. Pre-FM21
snapshots name clubs and divisions with the old `integer` DBID where FM26 uses
the `large` id, and 703 of 782 England real records carry only those, so their
deletes and cell edits can never match. **`lsop=3` (Clear) carries no snapshot,
so it cannot fail** - and SETTING a value resolves an old id perfectly well; only
MATCHING compares raw ids. Hence: Clear the grid and write the career fresh.
User-confirmed in FM26 on Rooney and Drogba.

**The career comes from the author's own procedure**: he deletes every
playing-history row from the prime season onwards and relabels the rest by ONE
constant, touching every row - so each op's first-touch snapshot is an image of a
real row (year, club, apps, goals, dates) and the whole real career is in the
file. Kept rows = those a first-touch year op relabels and no first-touch delete
removes; shift = (target - 1 if the last kept season has apps else target) minus
the last kept real year.

**Club spells move with the career**, or the two grids would contradict each
other. They are DERIVED from the rebuilt career - consecutive seasons at one club
are one spell, and **a loan never interrupts the spell at the parent club**
(Lampard's season on loan at Swansea sits inside one West Ham spell, not between
two of them); the loan gets its own nested spell and never breaks the chain - and each spell's JOIN date is, in order of preference: the
author's own last value for that club (already shifted to the file's season, so
it needs only the person's offset) when it still fits the run; else the real
image shifted; else 1 July of the run's first season. A date is only accepted
when its SEASON matches the run's first season (a January join belongs to the
season that began the previous July - Henry joined Juventus on 18 January), and a
year-only date is never carried. **Each spell then ends exactly when the next one
begins**, which is what every correct example shows (Rooney 31 August, Henry
18 January, Drogba 1 January); the last stays open. England 5 of 593 spell sets
fail to chain, Spain 10 of 635, Portugal 0 of 118.
Two things do NOT work and were tried: reading the spells grid directly (its
dates are rewritten every edition and a chained snapshot is indistinguishable
from a real one - Drogba), and following the author's dates blindly (his spell
dates lag his career relabelling by an edition or two - Rooney).

**Scale.** England 637 of 791 rebuilt, Spain 624 of 875, Portugal 144 of 194.
Three refinements got the coverage there:
- **Dominant shift, not a single one.** A row that appears to move by some other
  amount is a second relabel of a row already counted, so the dominant shift wins
  and the strays are dropped (Makelele {10: 22, 11: 4}, Lucho Gonzalez
  {17: 12, 18: 1}). A genuine 50/50 split is refused as "no dominant shift"
  (Sergio Conceicao {24: 4, 14: 4}).
- **The author's own Clear** means the grid is authored from scratch, so it is
  replayed from empty like a created player. A Clear that leaves nothing behind
  is a leftover from an old pass and is ignored.
- **A person holding BOTH a created record and a real one** is the "removed then
  rejoined" case (Gudjohnsen, Ashley Cole): FM dropped the person, the legend was
  recreated, and the two records later coexisted. Refused - it needs a hand fix,
  as the user confirmed.
Refusals are listed in the report: no row kept, **the kept career has a hole**,
no dominant shift, two kept rows in one real season at one club, and the mixed
created/real case. That last one matters: a hole is the symptom of
the kept/deleted split misfiring, which it does when the author's own shift is
small and real years overlap produced years (Szczesny came out with only a Legia
youth season). Refusing keeps the record exactly as it was instead of letting the
Clear delete real seasons.
Ops grow - Clear + insert + fill is ~6 per row - England 27,850 -> 34,568.
**Not reproduced**, and counted per player in the report: the author's edits to
other cells of a real row (apps, goals, youth, division, order) and rows he
inserted or copied that were never deleted again.

**Multi-step relabelling.** A row is not always moved in one go: Sergio
Conceicao's 1992 season went to 2006 in one pass and 2006 to 2016 in the next,
so the first relabel alone reads as a split (four rows +24, four +14) and the
record is refused. When the first relabels have no majority, each row is
followed to the END of its chain instead - a relabel keeps the row's club and
stats, so (year, club, apps, goals) identifies the row at every step - and the
majority test is retried on those. Applied only as a rescue: using chain ends
everywhere loses more records than it saves, because a chained end can be
followed into an unrelated row whose key collides.


**A club the author never touched.** The rebuild only sees rows the author's own
ops mention, so a club he never edited does not exist for it, and the Clear takes
that club's spell away with it (Kolo Toure's ASEC Mimosas). Where the spells grid
holds a first-touch image of a spell at a club the rebuilt career never visits,
begun before the first season the file reveals, that spell is put back at the
head of the chain. The playing rows at that club cannot be recovered - nothing in
the file records them.

**One slot, two images.** Two rows in one season at one club are a real pair
when the database keeps them apart, by competition or by order within the season
(Beckham played four league games and none in Europe for United in 1994). The
SAME slot twice is ONE row seen at two moments, because the author edited a cell
and the later image reads as a second row: Giggs' 1990 appears as 0/0 and again
as 2/1, and 2/1 is the row. Keep the latest image that still records a figure -
a later blank image is him retyping the row, not wiping the season (Sam Field).

**Three refusals that were the model's fault, not the file's.**

- *A row relabelled twice from scratch.* The author re-reads a record from the
  real database in a later edition and relabels the same row again, so one row
  carries two first relabels (Essien's 2002, Mark Hughes' 1985 and 1986). Where
  one of them is the majority shift, that reading is kept; dropping the row
  punched a hole in a career that was perfectly consistent.
- *Two rows in one season at one club.* Legitimate when the database keeps them
  apart, by competition or by order within the season - Beckham played four
  league games and none in Europe for United in 1994. Only the same slot twice
  is a misread (the author edited a cell, and the row's later image reads as a
  second row).
- *A hole in the career.* Refuse only a hole the model MADE, where rows dropped
  as strays leave seasons the Clear would then delete for good. A hole that was
  always there is just a career: Hasselbaink spent 1993 and 1994 at clubs the
  database does not carry.

**A row is never thrown away for being out of step.** Two more ways a real
season hides from the rebuild, both found on Hasselbaink:

- *Parked on the blank year.* The author moves a row to 1900 and restores it a
  pass later (his Atletico season). A park is not a deletion - follow it to
  where the row ends up.
- *Nudged by a different amount.* A row inside the career relabelled by its own
  shift is a real season the author pulled apart from another row of the same
  season (his 1990), not a misread. Keep it where the database has it. Only a
  stray OUTSIDE the career is dropped.

Taking the first reading of a row instead of the majority one was measured and
is equivalent (England 693 vs 694, Spain 684 vs 688, Portugal 164 vs 165) - the
majority rule is kept because it is never worse.

**One club, two id kinds.** Older editors write a club's integer DBID, FM21+
writes the large unique id, and the relation is exact: unique = DBID *
4294967297, verified against every club reference in every file. They are
normalised to the DBID everywhere a club is compared. Before that, one club read
as two: Xabi Alonso's Real Sociedad seasons appeared twice, once under each kind,
which also split his shift count and refused the record.

**Two shifts one year apart are not a disagreement.** A calendar-year league
overlaps a European season, so Solano's 1996 in Peru and his 1997 at Boca are
deliberately the same target year. A shift set spanning at most one year is
accepted without needing a majority. Rows are still placed by ONE shift: placing
each row at the author's own chain-end target was tried and is worse - it
collapsed Beckham's three youth seasons onto one year.

**A record the author deletes.** DELE means the record is gone, so every other
change he typed on it is a guaranteed failure in the editor. Only the deletion
is kept.

**Deleted AND relabelled is kept.** In a cumulative file the same row can carry
both a delete and a relabel, because the delete belongs to a later pass over a
re-imported database. The relabel wins: you do not relabel a row you want gone.
Obeying the delete cost McCarthy a Porto season - two of his Porto rows have the
same 23 appearances, so one delete swallowed both.

**A B team is not a transfer.** If the player never changed main club - his B
team years run straight into the first team's - then the first team's spell
starts when he joined the B team, and the B spell sits inside it exactly like a
loan (Julen Guerrero: Bilbao Athletic 2019, then Athletic Club, so Athletic's
spell opens 1/7/2019). The author's own first-team date, a season later, does
not override it. B teams are recognised from FM's own short names, which the
search index carries as `search_terms`: Bilbao Athletic answers to "A. Bilbao B"
and Athletic Club to "A. Bilbao", so "<parent> B" (also II, C, 2) is the test.
Nothing is keyed on a club id.

**The B-team merge, in full.** After the B years are pulled into the first team,
the first team can sit on BOTH sides of them - Sergi Barjuan's Barcelona 2016 and
his Barcelona 2019 are one spell, not two - so consecutive runs at the same club
are coalesced. The date the player joined the CLUB is the earlier of the two
runs, never the author's own first-team date.

**The four dates on the contract panel.** Proved from Fernando Llorente's record
against the editor:

| Editor field | Property |
|---|---|
| Date Joined | `Pcjd` |
| Date When Moved To Based Nation | `PCNj` |
| Date Last Contract Signed | `Pcsd` |
| Contract Expires | `Pcex` |

**`odvl` is decoration on a scalar change; ORDER is what matters.** A probe set
one field four ways - the editor's own value, empty, no `odvl` element at all,
and the new value itself - and all four took (`FM 26 XML Files/xmls/TEST - date
joined probe.xml`). What actually loses a change is what comes AFTER it: setting
a player's CLUB resets his Date Joined to the game's own date, and the club
change sits later in the file than the rebuild does, so a date written next to
the career is overwritten before the import finishes. The contract dates are
therefore appended at the very END of the file, after every other change.

**The joined-club date follows the spells; the contract is only filled in.**
The author writes his joined-club date in whatever season he was working in, so
it drifts from the spells the rebuild produces (Pantic reads 2016 against a
Panionios spell starting 2021). The spell left OPEN is the current club and the
source of truth.

TWO properties hold that date, `Pcjd` and `PCNj`, and both are forced. Which one
the editor shows is not worth guessing: Bakero came out right with only `Pcjd`
written, while Zidane, Pochettino and Etxeberria stayed wrong, and the one thing
they had that he did not was a `PCNj` - twice CLEARED by the author, which empties
the field and leaves the database's own date on show. Following it only where it
already agreed with `Pcjd` was not enough.

The contract itself is never overruled, only filled in. A start or expiry the
author set is his and gets shifted like every other date. Where the file says
nothing, the FM database's own value stands - the start of the target season for
anyone under contract, which is where all those 1/7/2025 dates came from - so a
plausible one is written instead: the START somewhere between the day he joined
and 1 July of the target season, the EXPIRY at the end of a season two to five
years out. A field the author CLEARS counts as unset. The draw is seeded from
the record id, so the same file always converts to the same dates.

A shifted expiry that lands on or before the target season would leave the player
a free agent the moment the game loads, so it is pushed out to the end of a
season two to five years away, keeping the author's own day and month. This runs
per RECORD after the offset pass, on the last expiry the record carries, which is
the one the game reads.

**The blanked last row is the season he is BASED ON, not a season he played.**
The author clears the apps and goals of the final row - the season about to be
played - and that row does not belong in the rebuilt career: Varela's Estrela
row is his 2008/09 base season, so his history has to end at Huelva. The row is
dropped and the anchor falls on the last season that still records figures,
which is also how the shift comes out right (Varela +2, Capucho +1, whose own
file already ran to 2023). A CLEARED figure elsewhere in the career is still
left alone - see the Solano note above.

**The two grids agree by construction.** The spells are derived first and then
write their dates back onto the rows they came from: the first row of a run
carries the join, the last row the leave date, the rows in between carry neither.
Before this, Varela's 2022 Sporting row said he left on 30/6/2023 while his
Sporting spell ran to 1/7/2025. This covers rebuilt REAL records; a created
player's rows and spells are both the author's own, so they are left as he wrote
them.

**A row's dates belong inside that row's season.** The author edits a row's join
and leave dates in one pass and its year in another, so the two travel
separately and a date can end up decades from the season it sits on - Capucho
joining Vitoria on 1/7/2050, Varela on 1/7/2032, which then leaked into the club
spells because the spells take their dates from the rows. Every rebuilt row's
dates are re-anchored to its own season, day and month kept: month 7 or later
belongs to the row's year, earlier than July to the year after. Both rebuild
paths do it. Records left untouched keep the author's dates, drift included.

**1 January is a year, not a date.** The author's own spell dates are preferred
over a default because they carry real transfer days (Rooney's 31 August, Henry's
18 January). 1 January is the exception: it is what the editor holds when only
the year is known, so taking it literally puts a summer move in the middle of the
previous season. It is refused like a year-only date, and the spell falls back to
1 July of the season the run starts.

A LOAN between the B team and the first team does not break the pair either -
consecutive runs already mean no other main club in between (Voro: Valencia B,
a year on loan at Tenerife, then Valencia, which is one Valencia spell from
1/7/2014).

**The B-team test needs every club looked up FIRST.** `is_b_team` reads the name
cache, and an unfetched club silently is not anyone's B team - which is why the
rule fired for Guerrero (cached from an earlier run) and not for Canales. Every
club the careers and spells mention is now fetched in one sweep before the
rebuild starts, so the answer never depends on what happens to be cached.

Reading the relation off the CAREER instead was tried and abandoned: a season
spent at two clubs with neither on loan is exactly what a MID-SEASON TRANSFER
looks like, and it merged Abbondanzieri's Rosario Central with his Boca. The
club's own name is the only thing that separates the two.

**A rename with no record to rename.** An id that is NOT DBID * 4294967297 was
invented by an editor for a person the author CREATED, in an edition this file
no longer carries. Where all that survives is the rename (names and biography,
no history, no ADDR here), it lands on whoever holds that id now and gives a
stranger's career the legend's name - Luis Figo in the Spain file is two ops, a
surname and a date of birth. Dropped as dead weight.

**Spells the career cannot see.** The rebuilt career drives the spells, so a
club with no playing rows would vanish. Three carve-outs put it back:

- *A club before the career*, taken from the spells grid where the author never
  touched the playing rows (Kolo Toure's ASEC Mimosas).
- *A youth club with no join date in the database*, only a leave date, which
  never reads as a spell at all - the author's own dates for it are in the file
  (Xabi Alonso's Antiguoko).
- *The club whose leave date the author CLEARS*, which is him saying "he is
  there now". If that club has no seasons in the career it is his next move, and
  it becomes the final open spell (Benni McCarthy stops playing at Porto and is
  at Blackburn from the season after).

**Ids have names (`fm_names.py`, `--names`).** A changeset unique id is
DBID * 4294967297 for PEOPLE as well as clubs, and the search index behind
fmref.com is keyed on the DBID, so every record and club in a report can be
named. Endpoint (public search-only key, read it from the site bundle if it ever
stops working):

    POST https://1r3p0ghdzwktqxu9p-1.a1.typesense.net/multi_search?x-typesense-api-key=...
    {"searches":[{"collection":"detailed_game_items","q":"*","query_by":"",
                  "filter_by":"type_id:=person && fm_id:=2003443"}]}   -> David Beckham

50 lookups per request, answers cached in `fm_names_cache.json`, ids stay ids
when offline. `type_id` is one of person / team / competition / nation /
stadium, and fm_id is NOT unique across types, so always filter on both.

**Names settle a bad identity link.** Two ids that resolve to DIFFERENT people
were never the same person, whatever their DOB and club old-values suggested.
Six such links in the England file (Phil Neville fused with Alen Boksic, Ciaran
Clark with Paul Dummett, Andreas Weimann with Ben Osborn), and three of them
were the whole reason the record could not be rebuilt: a fused pair has two
careers, so it never has one dominant shift. Only ids whose name conflicts with
the group's first id are split off, so a legend recreated under several ids
stays whole.

**The author's division edits are replayed (`--rebuild-real-history`).** The
rebuild writes the row the DATABASE holds, so a division the author typed in
himself was being dropped - that is how Steinsson lost three of his. An edit
cites the row as it was, so it is matched on club, appearances and goals, and
where two rows share those, on the year it cites (every year that row has ever
carried is known from its relabel chain). Only unique matches are applied.

ONLY the division and the fee. A figure edit cannot be placed safely: the author
also DUPLICATES rows, and a duplicate is identical to its original at the moment
it is made, so an edit meant for one lands on the other - it put 4 appearances
on the Solano season that has 40. A CLEARED figure is likewise left alone; the
database's own number is the safer answer.

**Every change needs a `db_random_id`.** Each record in the file carries one, and
one written without it does not take - the database's own value stands and reads
like the conversion ignored the field (that is why the joined dates still showed
1/7/2025 after being written). Grid ops get one from `clean_import.wrap`; the
contract dates now get one too, drawn from the record id so a rerun is identical.

**A date of birth that does not fit its career** is listed, never guessed at. The
author moves the birth date and the career separately, edition after edition, and
they drift apart until the record says a seven-year-old played 36 league games
(Genar Andrinua: born 2009, career from 2016). Age is measured at the first
SENIOR season, since a youth row at 15 is normal, and anything under 15 or over
48 goes in the report for a hand fix.

**Naming a refused record.** Real records carry no name in the changeset, only a
unique id, so the report lists every refused record by id together with the
career the file reveals (real years, club id, apps/goals). Open the id in the
editor to recognise the player.


**Costs, accepted by the user:** a row the author never touched is destroyed by
the Clear, and a hole in the run of seasons is the symptom - such records are now
REFUSED rather than rebuilt. **A real record is never renamed, so the file holds
NO name for it**: the report identifies each one by record id, the shifted date of
birth and the club, which is what the editor can be searched by;
an old club id that no longer exists in FM26 leaves a blank club; the kept/deleted
split can misfire when the shift is small; the rewritten file no longer carries
the real-career images, so ALWAYS regenerate from the FM24 source; and a real
person edited in two country files now has his grids cleared twice, so the last
file imported wins outright.

Superseded probes in `scripts/probes/`, kept as a record of what does NOT work - do not resurrect:
`probe_real_replay.py` (42% coherent, 52% invented duplicates),
`probe_real_statements.py` (9%), `probe_real_strict_replay.py` (16%),
`probe_real_shift_model.py` (the model itself, 73% of records fit it).

**Retirements - earlier claim withdrawn.** A person only needs the `PErt` Clear if
a retirement row exists, which the file cannot reveal; Rooney and Ljungberg have
none and are fine.

## 5f. Season calendars - which nation gets 1/1 - 31/12 (v9)

A club's season boundaries are a property of its **NATION**, not its tier: the
Brazilian fourth division runs the same months as the Serie A, so one entry per
country covers every club in it. `CALENDAR_YEAR_NATIONS` in the converter is that
table; everything not in it is European (1/7 - 30/6). It holds Brazil, Bolivia,
Chile, Colombia, Ecuador, Peru, Paraguay, Uruguay, Venezuela and the four Nordics
(Norway, Sweden, Finland, Iceland - spring to autumn, unchanged for a century).
**Argentina is deliberately NOT in it** - see below.

**This governs DERIVED dates only.** A date the author typed himself always wins -
his grid is read first (§5c, `dates_from_spells`). A club whose nation the index
does not resolve falls back to European, which is what every derived date used
before v8, so a cache miss can never move a date that was already right.

**Ties settled by hand: `NATION_OVERRIDES` in `fm_names.py`.** A club FM flags
EXTINCT carries no nation in the index, so v10 reads the competitions on its rows
instead - and where two countries are named in equal measure it reports the tie
rather than guessing. An override supplies the nation for one of those, and is
applied OVER the cache (on load and after every fetch) so a rebuilt cache keeps
it. Only a club the index gives no nation can be overridden, so it can never
contradict FM. Chicago Sting is the first entry: its Italy rows name Italian and
American competitions equally, and FM's own short names say "Chicago (NASL)"
(user, 2026-09-08).

**Why nation and not division.** Both are in the same fmref index record. Division
goes null for a club outside a playable league - defunct, merged, dropped to
regional football - which is disproportionately where a legend's old clubs sit
(Argentina file: nation missing on 6 of 177 clubs, division on 8), and it would
need hundreds of competition names mapped instead of a few dozen countries.

**A nation is only in the table if its calendar never MOVED.** USER RULE
(2026-09-07): a league that has changed its season calendar cannot be described by
one constant, because which boundary is right depends on the SEASON, not the
country. `ERA_CHANGED_NATIONS` holds those, they keep the European default, and a
**real** record whose career touches one is reported instead (see below).
**Argentina is the case in point**: two championships inside one calendar year
through the 70s and 80s (Metropolitano and Nacional), then unified on the European
calendar (Apertura/Clausura), then back to a calendar year. This is also the
correction to an earlier reading of the data - the author dating Argentine clubs
1/7 - 30/6 is not him being sloppy, it is him being RIGHT for the era those
legends played in. **Brazil is the one volatile league the user is confident
enough about** to date 1/1 - 31/12 anyway. Do not add a nation on the strength of
its calendar TODAY without checking whether it has always been that way.

**The table is real-world calendars, NOT induced from the author's files.** The
report's **"Season calendars used for derived dates"** section lists every nation,
the calendar applied, the derived dates written, and what his own dates there
imply, plus a callout where the two disagree - so a wrong entry is visible rather
than silent.

**Judge that evidence on the JOIN date alone.** A spell's leave date belongs to the
club he is going TO, not the one he is leaving - a spell ends exactly when the next
one starts - so a Swede moving abroad correctly leaves on 30 June, and reading that
as European evidence against Sweden is simply wrong. Judging on the join/leave PAIR
put Sweden at 5 against 5 and the user (rightly) challenged it; on the join alone it
is **28 on 1/1 against 3**. Join dates across all five files: Norway 11-0, Sweden
28-3, Brazil 95-20, Uruguay 20-6, **Argentina 60-39** - the split one, which is its
calendar having moved. A callout needs a sample of 5+ AND a 70% lean, or it fires on
noise (Portugal 3-against-2, Romania 2-against-1 were false positives at a looser
threshold; South Africa's 5-0 is real).

**Report: "Real records in a league that changed its calendar".** REAL records
only - created players are the author's own invention and are already coherent, so
they are treated like any others and not listed. Nothing here is repaired or is a
converter fault; it is the shape of the career FM itself holds. Four signals,
built against the three records the user picked out of the Argentina file:
- **more than one row in a year** - Veron's 1996 is Boca 17 apps AND Sampdoria 32,
  an Argentine half-season and a European season sharing a calendar year;
- **apps over 50 in one row** - Bochini's 57 in 1977 is the Metropolitano and the
  Nacional added together (Fillol's 58 in 1974 and 56 in 1976 likewise);
- **no apps and no goals at all** - Celso Ayala's two Olimpia seasons;
- **a gap** - years with no row between two that have one.
Flagged: Spain 35, Italy 30, Argentina 17, England 7, Portugal 5.

**Report: "Club spells that disagree with their own career rows".** CREATED players
only - their spells grid is the author's own and is carried through untouched (only
year-shifted), so a mistake in it survives the conversion. Real records are not
checked: their spells are DERIVED from the career, so the two grids cannot disagree.
The rows at a club and the spell at that club must cover the same seasons; one year
of slack either way is allowed (a European season labelled Y ends on 30/6/(Y+1)).
Three shapes, all reported and never repaired:
- **spell runs past its rows** - Paulo Sergio's Novorizontino reads 2015-2017 against
  a single 2015 row;
- **spell ends before its rows do** (the inverse);
- **spell joins in the wrong season**.
The usual cause is a relabel pass that moved the JOIN dates with the rows and left the
LEAVE dates behind: Paulo Sergio's FM19 pass moved Novorizontino's join 2014 -> 2015
(right) and its leave 1/1/2014 -> 31/12/2017 (wrong), and did the same to Rio Branco.
Counts: Spain 209, England 154, Italy 137, Portugal 80, Germany 57, Argentina 1.

**Same-season joins are SPREAD across the season** (user rule, 2026-09-07). Two runs
starting in one season both derive that season's opening date, and the chain - a
spell ends when the next begins - then leaves the first of them starting and ending
on the same day. Petkovic played for Red Star, Sevilla and Real Madrid in 1995/96 and
Sevilla collapsed to 1/7 -> 1/7. Nothing in a career row says WHEN inside a season a
move happened, so the derived joins are spread evenly in row order - invented exactly
like the 1 July they replace, but ordered and non-degenerate. Two traps, both hit:
- **order by the row order WITHIN that season**, not the run's lowest row order
  overall - a run reaching into the next season is first THERE, which put Real Madrid
  ahead of Sevilla;
- **stop at the next move, not the season end** - the season after a calendar-year
  club opens on 1 January, and spreading to 30 June past it gave Racing Santander a
  two-day spell before Vitoria. A cross-calendar trap: it would hit every South
  American file.
Only DERIVED joins move; a date the author gave, or one read off the real database,
stands. Zero-length spells 366 -> 263 across the seven files. The remainder is NOT
this bug: 175 are the author's own on created players (his grid is carried through
untouched - Paulo Sergio's FM18 Novorizontino was 1/1/2014 -> 1/1/2014) and 88 are
still derived, in two shapes - a return to a former club where one of the two joins
came from the author or the real DB (Del Grosso, Montella), and records whose rebuild
was SKIPPED so the author's grid survives shifted (Causio, Gentile).

**RULE (user, 2026-09-07): a spell date of 0 is FILLED from the playing history.**
`fill_zero_spell_dates`. The author leaves a created player's Date Joined / Date Left
as **0** - FM's unset date - and the row then reads "0" in the editor even though his
PLAYING history carries the dates (Jair Rosa Pinto: all five spells 0, every career row
dated 1/1; Zico's created twin `Arthur Antunes Coimbra`: Flamengo join 0). Where a zero
sits, take the date from the spell the career derives for the same club.
- **Only zeros are written.** A date he typed stands; a blank Date Left on his current
  club stays blank (a blank is not a zero - there is no op to rewrite).
- **Matched as an order-preserving SUBSEQUENCE**, not one-for-one: his grid is often a
  subset of the career, listing the clubs that matter and skipping a loan or a return
  (Moacir Barbosa's grid reads Vasco then Ypiranga against a career of Ypiranga, Vasco,
  Ypiranga). If a row finds no club after the one before it, the whole player is left
  alone - the same all-or-nothing rule as `dates_from_spells`.
- **Rewriting a value means RE-THREADING the `olvl` chain.** Every op cites the row
  state it expects and the editor resolves that to the FIRST row that fits. Change a
  date and the next op on that row still quotes the value you just replaced, so it
  matches nothing and is **silently dropped** - Jair's Date Joined took and every Date
  Left stayed blank. After rewriting, walk that row's own ops in order and rewrite each
  later `olvl` to the state the row actually has. The source file is internally
  coherent; editing it in place is what breaks the chain. **This applies to ANY in-place
  edit of a grid op, not just this rule.**
- **It MUST run after the year shift.** A zero is a SENTINEL, so it survives the shift
  untouched; filling before the shift lets the shift run over the value just written.
  The created-career rebuild happens after the shift loop, so the fill sits at the end
  of that block.
Filled: Brazil 18 on 6 players, England 7 on 5, Argentina 1, Germany 1. Zero dates in
the output: Brazil 39 -> 21, England 27 -> 21, Argentina and Germany to 0. The
remainder is 32 created players whose grid could not be matched to the career and 11
real records whose rebuild was skipped (their grid is the author's, only shifted).

**Verifying a grid edit needs an EDITOR-FAITHFUL replay.** `replay_spells` reads ops in
file order and does NOT model first-match `olvl` resolution, so it showed Jair's dates
as applied when the editor would drop them - which is how the bug reached the user.
A faithful check simulates: `lsop 0` adds a blank row, every other op resolves its
`olvl` to the FIRST matching row, and an op that fits none is dropped. It reproduced
the symptom exactly (4 ops missing, all Date Left blank) and confirmed the fix (0).
Only meaningful for CREATED players - a real record's rows live in FM's database, not
in the file, so a from-empty simulation counts all their ops as misses.
**Finding:** the author's own created-player spell ops miss a lot even untouched -
Spain 343, Portugal 324, England 284, Italy 209, Germany 104, Brazil 8, Argentina 1.

**RULE (user, 2026-09-07): every report ENDS with a "Players to check" table.**
One row per player the report flags ANYWHERE - anomalies, anchorless, era-changed
league, spell/row disagreements, playing history not rebuilt, holes in the career,
all four date-of-birth classes, unreadable dates, ambiguous identity links - with
the **player's name (or id)** and the **club he is at (name or id)**, plus short
reason labels. The point is to work a file from ONE list instead of a dozen
sections; the detail stays in the section each reason names. The club falls back
from `Pcti` (only set where the author moved him) to the open club spell, then the
last spell, then the last club in the playing history; a "-" means the file carries
no club for him at all. Germany: 167 players, 24 without a club.

**Names come from parts as well as `Pfln`.** Plenty of created profiles carry no full
name, only `Pfna`/`Psna`/`Pcna` - Paulo Sergio is one - and reading only `Pfln` left
them all labelled "(existing DB record, no name change)" everywhere in the report.
`person_names` composes from the parts; on the German file that cut unnamed mentions
from 94 to 19.

**`db_random_id` is unseeded** (`clean_import.py`, module-level `random`), so two
runs of the same input are never byte-identical. Comparing outputs means
normalising `<integer id="db_random_id" .../>` out first - otherwise every file
looks changed.

Where the calendar is applied: run joins, B-team joins, loan joins **and loan
leaves** (a calendar-year season ends on 31/12 of its OWN year, a European one on
30/6 of the NEXT), the move after the last season played, both "1/1 means the
year, not the date" coercions (skipped where 1 January really is the season
opening), and the contract start/expiry in `sync_contract_dates`.

## 5g. FM26 -> FM27 - `--offset 1 --from-season 2025` (2026-11-10)

The FM26 files (`../fm_26_xml_files/`) are NOT
the old cumulative sources: they are the converter's own `- clean` output,
re-saved by the FM26 editor (header build 3733), plus the user's FM26 work
(Portugal: 89k FM26 changes). Every career was already placed on 2025/26 once,
and the relabel images the rebuilds read were removed by that conversion. So
FM27 is a **uniform +1**, never a re-anchoring and never a rebuild:

```
py scripts/convert_edition.py IN.xml OUT.xml --offset 1 --from-season 2025 \
   --shift-staff-by-edition --flag-year-only --names --report OUT.md
```
Output goes to `../FM 27 converted files/`, named
`FMPT Legends - <Country> - target2026.*`. No `--rebuild-*` /
`--drop-retired-adaptations` flags.

- **Target mode would be wrong here**: FM26 hand edits on real records often touch
  one old row only, so they "anchor" at 2008-2023 and would get +3 to +18. The
  anchor is only CHECKED (report: "Careers that do not read season 2025").
- **No moving ops onto a primary id** in this mode: the input is already
  consolidated, and the first run retargeted 11,210 changes on unchecked links.
- **Staff are no longer shifted by plain `--offset`** (they were, silently).
- **The free-agent expiry push** runs against `from_season + offset`.
- **Split last season** (`season_in_progress`, both modes): an empty row beside a
  finished one, or a calendar-year club with figures ordered >= 1 as the LAST row
  of the season, is the season being played (record 2826603737111642378: Brazilian
  club 29 apps order 1, European club empty order 2, joined 1/7/2025). In the
  `--from-season` check only, an empty YOUTH row before 2025 is a finished youth
  season (Abiodun Agunbiade); at 2025 it is the base season.
- **Report lists** for a hand in FM27: careers with no `Pdob` op (history moves,
  the FM27 database's own DOB stands - add the year by hand; Portugal 66), and
  REAL records whose grid was edited without a Clear (they cite FM26 database
  rows, which FM27 may hold differently - the editor drops the edit; Portugal 297).

**Staff, `--shift-staff-by-edition`.** Staff were never shifted by any earlier
conversion, so each record is still in the frame of the edition that wrote its
dates, and goes to the landing season: FM26 +1, FM24 +3, FM17 +10. User rule:
the edition MOST changes were made in. Implemented as the edition that LAST wrote
the date of birth (the author moves it on every relabelling pass), majority as
fallback - because the CUF Barreiro managers (Manuel de Oliveira Santos, Carlos
Francisco Santos da Silva) were created in FM15 and moved in FM16 and FM17, so the
majority (FM15, +12) is two years too many. The report shows both readings and
marks where they differ. USER DECISION (2026-11-10): follow the date of birth
even where it splits the record. Pedroto was created in FM24, and in FM26 only his
DOB and contract were moved +1, never his spells: he gets +1, so the DOB and
contract stay as set in FM26 and the spells stay a season behind them, as they
already were in the FM26 file. Same for the other created staff edited in FM26.

Validated on Portugal: 281,755 changes in and out, every date +1 (staff by their
own offset), no `odvl` moved, all 1,487 cleared careers replay to source +1.

## 5h. FM27 database fix - `scripts/fm27_fix.py` (2026-11-13)

The converter only moves dates; FM27's DATABASE also dropped people, turned players
into staff and moved current players. `fm27_fix.py FILE` fixes a converted file IN
PLACE against FM27 (always starting from `old/<name> - unfixed.xml`) and writes a
status per legend to `legends/fm27_status.csv` (Comparativo colours: green, orange,
yellow, red, blue, purple, pink). The rules are in its docstring. In short:
real legends' histories are rebuilt by running the converter's real-record rebuild
on the FM26 file straight to 2026 (never patched); age = FM26 date of birth + the
career shift matched season by season; club from the Drive squad sheet
(`work/<country>_sheet_clubs.json`, read through the signed-in browser pane - the
pane cannot download, and the sheet API through the chat is too heavy); type change
first for staff, positions 20s first; dropped people recreated on ids from
`creator/ids.json`; negative PA for players born 2005+; pre-FM24 profiles and
never-rebuilt created careers flagged for a hand fix. `scripts/legends_index.py`
writes `legends/players_index.csv`: every record in every FM27 file.

Database facts learned on the way (verified against first-touch FM26 `odvl`):
- `fm26_install.db_dir(edition)`: FM26 `2620`, FM27 `2700`, same file layout.
- `basic_people_db` rows are no longer the FM18 sizes; `fm_db_people` now walks them
  by frame (FM26 723,009 people, FM27 701,094 - the same set as `people_db`).
- people_db record: byte 4 type, 36-49 positions, 50-103 the 54 attributes (FM18
  layout + 6). CA/PA/reputations are 16-bit near 5-13, order unsettled: never read.
- The FM name index (fmref) now serves FM27 for live people (40/40 type checks) and
  keeps stale FM26 entries for dropped ones - "missing" comes from the database.
- More of the record (user's examples and two probe files, 2026-11-13): height
  byte 132, body type 134 (`Pbdt` 1-5); after the date of birth: ethnicity +5
  (`Peth`), skin tone +8 (`Pskt`), nationality (index, DBID) +13, personality +21
  (Pada Pamb Ploy Ppre Ppro Pspo Ptem Pcvy), birth city (index, DBID) +29;
  home-grown = 16-byte entries (row, DBID, 00 00, 01/48 club or 08/46 nation,
  01 ff 00 ff); languages = a count then (row, language DBID, fluency) - the
  native language is not stored (the game derives it). NOT locatable: hair colour
  and length (`Phcl`/`Phln`, five labelled players fit no byte) and preferred
  moves (`PM**` booleans; the files only ever switch moves on, for staff).
- FM24 (`db_dir(24)`: the GAME folder `Football Manager 2024/data/database/db/2430`,
  8-byte headers, `pl_hist_id` uncompressed) has every fixed field one byte earlier
  than FM26 (positions 35, attributes 49, height 133, no body type) and 4 bytes fewer
  between skin tone and nationality (nation +13, personality +17, city +29). Verified
  3372/3372 against FM24-built odvl. Its playing history reads with `History(24)`.
- The date of birth is the one right after the full-name string (`dob_pos`); searching
  the record for the date's bytes hit an earlier field for some people.
- FM26 other nationalities: count at dob+37, then 16-byte entries with the nation DBID
  at +43 (Danilo Pereira, Gelson, Nani, Deco, Pepe). FM27's birth block is laid out
  differently and is not decoded.
- **Whole-grid writes** (`<list id="new_value">`, the FM26 editor's bulk add: Portugal
  175 playing histories, 150 spell grids) were NOT shifted by the converter until
  2026-11-13; `convert_grid` now moves every year and date in them. Rerun the
  conversion before `fm27_fix` on any file converted earlier.
- `fm27_fix` handles a refused real-record rebuild three ways: a career the file writes
  itself (Clear or whole-grid write) is kept; FM26 edits on FM26 rows are replayed on
  FM26's own rows, +1, Cleared and rewritten; a lost legend left in FM24's frame
  (Secretario, Eurico Gomes, Mikel Agu) gets career and birth date moved the years
  still missing (FM24 +3 in all). Staff->player with no FM26 attributes takes them
  from FM24 (Edgar Costa); a complete pre-FM24 profile stays a hand fix.
- The editor's language grid is `PElg` (columns `lang`, `prof`, `csln`, `proe`),
  the native language `dfln`.
- 242 Portugal real legends were ALREADY missing in FM26; 157 had been rebuilt as
  created records (`rebuild_lost_records`), the rest silently never loaded.
- **FM17** (`db_dir(17)`: the game folder `Football Manager 2017/data/db/1700`, zlib):
  the FM18 layout - positions 30, attributes 44 (each property peaks at its offset
  against FM17-built odvl), height 121; birth block from the date: ethnicity +4, skin
  +6, nation ROW +7, personality +11, city ROW +19 (rows turned into DBIDs by
  `fm_db_world`). Some names are id-only (zero-length string): `dob_pos17`. Used for
  recreations no newer release has (Bosingwa, Fernando Prass): FM26, else FM24, else FM17.
- **FM27's birth block** is one byte longer after the skin: nation +18, personality
  +22, city +34 (FM26 +17/+21/+33). Some FM27 names defeat `dob_pos`; `dob_pos_any`
  falls back to the string-and-date scan and refuses a block with a 0 personality.
- **CA/PA** are i16 at bytes 11 and 13 in FM17, FM24, FM26 and FM27 alike (reputations
  near them: current 7, home 5, world 9 in FM24).
- **Old twins** (`created_twin`): a real record whose legend the file already carries as
  a created record - same birthday, the created record's surname (or the whole one-word
  name) among his names, and the same club family (Estrela da Amadora = Estrela da
  Amadora SAD by distinctive name words). FM27 still has him: every change on the real
  record is dropped (user: drop only, no retirement - Chainho 522, Bilro, Costinha,
  Sougou). FM27 lost him: not recreated (Miguel = Miguel Monteiro).
- **Comparativo duplicates** (appended rows): same club, overlapping positions, CA within
  5, PA within 5 or a negative PA whose range covers the other, a shared name word (one
  word only with both CAs within 3); the status goes to the existing row. Matched against
  rows of ANY Editor File (Samu Aghehowa's row is under Spain). Rebuilt by
  `work/rebuild_sheet.py` from `fm27_comparativo_append.py <Country> --all`.
- **Squad membership** (user, 2026-11-14): a PLAYER at a club the country's squad sheet
  lists must be in that club's squad (`work/<country>_sheet_squads.json`, written by
  `fm27_sheet_clubs.py`, Camadas Jovens and Avulsos included). Not there: every change
  dropped, not recreated, no retirement (Vitor at Pacos, Karim Fellahi at Estoril;
  Portugal 61). Rows are matched one to one, best name first, the sheet's rough
  position only breaking ties - except goalkeeper vs outfield, which never match (the
  sheet's GR Domingos is not Patalino). Clubs compare by name too (`club_family`): the
  sheet writes U. Leiria / UD Leiria, Sp. / SC Espinho, and old Estrela da Amadora vs
  the SAD, which resolve to different ids. Two records on one sheet row are flagged
  orange, not dropped; a full two-word name the sheet has at ANOTHER club is asked
  (orange), not dropped. No matching by elimination - it paired Vitor with Andrezinho.
  Staff are not checked (the sheet lists only the coach and president).
- **Membership, user's rules (2026-11-14/15) - `scripts/fm27_membership.py`.** Replaces the
  squad-sheet club moves and the squad match: NO club is ever moved by a sheet. Per player:
  name = Common Name, else First + Last, else full name (real records with no name change
  read it from FM's own name tables, `Edition.names`: server_db.dat holds first, second and
  common names as numbered entries - Tinaia is common name 48928); club = latest club
  change of the whole person (club set, else open spell; loan club `PLcl` counts too),
  else the FM27 database's. A Comparativo row with that name at that club, CA within 10
  of CA and PA within 10 of PA (PA = the latest of PPAB / PPAR - a negative PA lives in
  PPAR) is his row. Names: exact first, then accents/special letters folded (o-slash = o),
  then a short name inside the full one / words reordered; ties by position, then
  nationality. No row: his name at his club in ANY country squad sheet
  (`scripts/fm27_sheets.py` reads work/squad_sheets/*.xlsx, Drive xlsx exports) -> added;
  youth tab only -> added if 19 or younger on 1 July 2026; nowhere -> removed. A record
  with any FM26/FM27 change (build 3733+) is never removed (kept, added orange); an FM24
  one that fails is held for the user. FM27-database moves the file never re-clubs are
  set back to the Comparativo club (yellow). Hand aliases: legends/<country>_name_aliases.json.
- **Split records.** A file-created record edited in a later editor keeps its high 32 bits
  under that editor's session id (low 32 = the new DBID): Crisanto 3718543889831847463,
  FM26 edits under 3718543890439258016. `whole()` reads both as one person; removed together.
- **Club tests ignore words under 4 letters**: FC Porto's "FCP" begins Pacos de Ferreira's
  "FCPF" and made the two one club.
- **The negative-PA rule never overwrites an author's PPAR** (Ze Beto -75).
- Comparativo writing: `work/write_comparativo.py` (statuses K/L, appended block, second
  records and same-player duplicates attached to their existing row).
- **Staff membership** (user, 2026-11-15, `M.decide_staff`): the players' rules against the Comparativo
  Staff tab (`work/staff_now.json`), CA/PA = staff ability (`Ncra`/`Npta`). No row: the squad sheets list
  staff too (T, Adj., Pres.) - found keeps him; FM26/27 record kept (orange); everyone else removed, FM24
  ones too. Only HEAD COACHES (PCJO 5, or no job and T in the sheet) get a new row. Real staff edited
  only on staff fields (chairmen, directors) are not legends and go through `other_staff()`; FM27's own
  non-players the file merely touches (Ptaj, Pcti) may only claim a row (Mariano Maroto). Staff twins
  (a real record of a created staff legend, same name and club - FM26/27 had lost the real one) are
  dropped. FM27 moves undone like players (Sergio Fonseca -> Ac. Viseu, Marco Couto -> Moreirense).
  Staff gone from FM27 are red, never recreated (Luis Filipe Vieira). The LATEST `Ptyp` decides both
  ways: a dcty-1 creation later set to 2 is a player (Andre Cruz, China). Club aliases with no shared
  name: `legends/club_aliases.json` (AVS Futebol SAD = Desp. Aves).
- **Staff with no attributes stay staff** (user, 2026-11-14: Goncalo Pedro, Joao Pedro
  Sousa): no type change when neither the file nor any database has attributes.
- **PA below CA is raised to CA** in the file and the Comparativo (user, 2026-11-14).
- **`as_dbid`**: a changeset id is DBID * 4294967297, so divide only at >= 2^32. The old
  10^8 cut turned new DBIDs (2000030636, Estrela da Amadora SAD) into 0.
- **FM17 date of birth**: a candidate needs a year 1850-2010 (not 1900), a nation row
  under 300 and personality values <= 20 (0 is FM17's unset); a name id read as a date
  made Avelino and Vitor Algerian.
- **Sheets: never set a basic filter with sortSpecs before writing by position.** It
  re-sorts at once, and the filter range then decides which columns move: a status
  column outside it stays put and misaligns every row. Players' filter now spans A:L
  with no sort (2026-11-14, restored to 16:47 and redone after exactly that).
- **Club tests, three more traps (2026-11-15/16)**: `club_family` reads the OFFICIAL name
  only (nicknames: Sporting's "Leoes" began Maritimo's "LeoesdaMadeira"), needs every
  word on BOTH sides (FC Porto is not FC Porto Lausanne), and two different initials are
  two clubs (A. Madrid / R. Madrid). `Clubs.same` matches whole words, not prefixes
  ("Porto" began Rio Ave's "PorTodosVencer"). Dates of birth up to 2013 (FM27 youth).

## 5i. FM27 Part 2 - current players at the legendary clubs (2026-11-16)

FM27 squads at a country's own clubs with more than 10 legends in its file, B team and
loaned-out players included (the FM name index lists a club's players by `team.id`).
Rules in full: memory `fmpt-part2-squad-rules`. In short: only players with 5 or fewer
changes in every file are touched; loaned-in players are their club's job; a player the
squad sheets list at a club his FM27 history passes through is placed there; otherwise a
non-international below the PA bar (fixed PA 120 or less, or a negative code below -75)
is retired (no club + one PErt on 30/6/2024), and the rest go to their youth club - a
HOME-GROWN club from his FM27 profile (`Edition.home_grown`), the one a squad sheet lists
him at, else the later one, season = his last season there aged 18 or under (age at
31/12); no profile club -> the club with most seasons aged 15-18, B sides to the parent;
no season at 15-18 at all -> his first club and season; youth CA a random 70-95 above
100 CA, else 85% of it; PA one range down - in the youth tab of the club's country squad
sheet AND a players-for-script row. The PA bar applies to seniors too. A SENIOR squad
listing at another club of his history keeps his FM27 CA/PA, Season = his season there
with the most league games (oldest on a tie); a YOUTH-tab listing counts only at a
home-grown club (not Jorge Silva's loan at Boavista) and is placed like a youth player. Internationals = senior OR youth caps in FM27 itself
(`Edition.intl_caps`), placed even below the PA bar. Changes to delete in other files:
`legends/part2_delete_later.json`. All 46 Portuguese clubs written (Porto, Benfica and
Sporting 2026-11-16, the other 43 on 2026-11-17); the scripts were then `work/part2_*.py`, now `scripts/fm27_part2.py`
(`part2_clubs` club list, `part2_dry` dry run + plan, `part2_write_xml`,
`part2_cj_write` youth-tab inserts for every layout, `work/squad_sheet_ids.json` the
spreadsheet ids).

Facts learned on the way (2026-11-16/17):
- **FM27 international caps**: `(caps, goals, youth caps, youth goals)` sit 64 bytes after
  the run `ff ff bf 00 ea 07 bf 00 ea 07 00 00 ff ff ff ff`, which every FM27 player
  record holds exactly once (probe file: Ronaldo 230/146/10/3).
- **A third date-of-birth reader**, `dob_pos_sig`: a date followed 12 bytes later by
  `03 01` and a plausible nation id at +18, taken only when exactly one place fits
  (Tsoungui, Galcik). `Edition.names()` must NOT use it: those records lay their name
  ids out differently and read as strangers' names (Paciencia as "Carpegianni Bruno").
- **Youth-tab layouts**: Portugal, Spain and Italy keep a per-row ORDER FORMULA in column
  E (`=IF(B2="";"";LET(...))`, GR 1 ... PL 10). Rows deleted or inserted by cells (not
  whole rows) misalign it into `#REF!`: after a write, copy E2 down the whole column with
  PASTE_FORMULA. England's tab starts at B2 in English (Player/Position/Country/Team);
  Austria writes Nome/Clube; Avulsos tabs add Pais do Clube and are only loosely sorted.
  A club's block is its longest run of consecutive rows (loose rows sit at the bottom),
  and a spelling that resolves to the club itself beats a relative (Vitoria SC, not FC).
- **Players-for-script** values are pasted as typed text: numbers and the date of birth
  (d/m/y, pt locale) become real numbers and dates.
- **Progress lines** (`scripts/progress.py`): every long script says which player it is
  on, on stderr; `FMPT_QUIET=1` silences them.

## 5j. FM27 per country - the full run, and the rules settled on the way (2026-12-10)

Part 1 and Part 2 are done for every country (Part 2 finished 2026-12-15). The
Comparativo is written for Portugal, Spain, Italy and England; the other 29 are
next, now that `fm27_repair.py` has run on all 33 files (2026-12-17). Where the work stopped is in
`HANDOFF.md`. Commands for each step are in `README.md` (Runbook §7-§9).

**Order for one country.** (1) squad sheets exported to `work/squad_sheets/`
(`.xlsx`, Drive), `fm27_sheets.py`, `xlsx_to_dump.py` + `fm27_sheet_clubs.py`;
(2) the Comparativo Players / Staff tabs saved as `work/players_now.json` /
`work/staff_now.json`; (3) `fm27_fix.py` (always restarts from `old/<name> -
unfixed.xml`); (4) `fm27_purple.py <Country>` (first time with the creator,
after any later `fm27_fix.py` rerun with `--no-creator`), then
`fm27_finish.py <Country>`; (5) a probe of named
players for the user (`fm27_probe_cut.py`); (6) the Comparativo
(`fm27_comparativo.py`, `fm27_comparativo_append.py --all`,
`fm27_comparativo_rows.py`, then the write); (7) `legends_index.py`; (8) Part 2
(`fm27_part2.py clubs/plan/xml/youth/pfs/written`, §5i). Commit after the user
has seen the probe.

**Rules settled 2026-12-09/10 (user):**
- *Moved to a senior team.* A legend held because a squad sheet lists him at
  ANOTHER club is dropped (every change) when that listing is in a senior tab -
  Atual or Histórica, both count - and one of his nationalities matches the
  row's nation cell (three-letter codes, "ITA/BRA", or Portuguese names; the
  nations come from the file's `Pnti`, the FM27/FM26 birth block and the name
  index - FM27 second nationalities are not decodable). Toloi (Goiás legend,
  Serie A - Atual at Atalanta) is the case. NOT counted: one-word names (too
  common: Paulinho matched a Livorno Paulinho - they stay held, orange), free
  agent tabs ("Jogadores livres") and rows with no club. Youth tabs and protected
  (FM26/27) records stay held. Status "dropped", reason "moved to a senior team:
  <sheet> / <tab> has him at <club> (<nation>)".
- *"Edited in FM24" ignores the converter's stamps.* The FM24->FM26 converter
  stamped build 3569 on its own `Plhs`/`Pnph`/`PPsT` rebuild ops and on the
  contract dates it appended (`Pcjd`/`PCNj`/`Pcsd`/`Pcex`), so "any change at
  build >= 3569" held almost every old record as an FM24 edit (Cheryshev).
  `fm27_fix.edited_in_fm24` counts those properties only from build 3733 (FM26)
  up. Real FM24 edits left: Trent Alexander-Arnold, a handful in Spain.
- *The user's FM26 work is read from the FM26 source*, never from build 3733 in
  the FM27 file: there 3733 is mostly `fm27_fix`'s own rebuild, stamped with the
  FM26 header.
- *Purple records with a career or date of birth set in FM26* keep fm27_fix's
  version and skip the purple rebuild, when that version's career ends by 2025
  (Patacas, Domingos and 12 more in Portugal). A broken one (rows in 2026:
  Sérgio China) is still rebuilt. Keeping ONLY the FM26 changes was rejected:
  the type change, attributes and date of birth live in the older changes.
- *The creator's missing date of birth.* When the creator writes no `Pdob` ("No
  DOB in any source", 41 players), the merge keeps the file's own - removing it
  showed FM27's real age (Josué: youth attributes at 34).
- *Newer changes in another file* (2026-12-10): a record this file never edited
  in FM26/27 that another country's FM26 source DID edit (build 3733+,
  `fm27_fix.fm26_edited`) belongs to that file - every change here dropped (Samu
  Aghehowa and Gaizka Larrazabal, Portugal's; same case as Abel Ruiz).
- *A held legend whose row is at the sheet's club reclaims it* (2026-12-10):
  `moved_back` also takes held players, even with a club the file set, when the
  squad sheet that holds him names the club of his Comparativo row (exact name,
  CA/PA within 10). Victor Valdes: an FM16 pass moved him Barcelona -> Real
  Sociedad; club set back to Barcelona.
- *User decisions* (`legends/<country>_decisions.json`): `remove` drops a record,
  `not_twin` keeps a real record the old-twin rule would drop (Ivan Helguera
  Bujia kept, the created Ivan Helguera Borja removed), `set` pairs a record with
  a Comparativo row and/or sets its PA ({uid: {"row": 930, "pa": -8}}: Joaquim
  Rife, not Joaquin of Betis).
- *A purple player whose club changed after a rerun*: `fm27_purple.py <Country>
  --only <uid>` reruns the creator for him alone and swaps his changes into the
  cached output; a plain `--no-creator` rerun keeps the stale club.
- *Squad-sheet doubts to keep in mind:* a legend the sheet places at a club his
  record does not (Víctor Valdés: record at Real Sociedad, sheet at Barcelona) is
  set back by `moved_back` (see above); Neymar (record PSG, sheet Santos) is a
  one-word name, so held.

**Rules settled 2026-12-10 (user, after the Portugal/Italy/England reruns):**
- *The same player at another club has his nationality and his position.* A
  squad-sheet listing at another club (the hold) and a Comparativo row a moved
  legend goes back to (`moved_back`) count only when the row's nationality and
  position agree with his, where both are known (`M.same_kind`: positions in
  broad groups gk / def / mid / att). Portugal's Aldair is not Roma's Brazilian
  centre-back; Italy's Brazilian Nene is not Benfica's Portuguese striker.
- *Which file owns a person edited in several:* the one whose FM26 source has
  the NEWEST change for him, then the MOST changes (`fm26_stats`). Replaces the
  squad-sheet test and the FM26-only test: Sydney van Hooijdonk is Portugal's
  (65 changes vs the Netherlands' 3, both FM26); Samu Aghehowa, Abel Ruiz and
  Marcus Edwards (England) are Portugal's.
- *Where a legend's nationality comes from* (2026-12-10): the file's `Pnti`, the
  FM27/FM26 birth block and FM26's other nationalities - never the name index's
  "nation", which is his CLUB's country (Rudiger at Real Madrid read as Spanish).
  The senior-team drop may still use it, since it only drops on agreement. The
  sheets write a nation as a FIFA-style code or its Portuguese name
  (`SHEET_NATIONS`, `PT_NATIONS`); a cell naming no nation we know ("MAL", which
  could be two) never blocks a match. `same_player` in the decisions file says a
  listing is him whatever it says (Dadasov, Vojak, Sergio Fernandez); Avulsos
  tabs count as senior (Ali Adnan, dropped).
- *The old-twin rule never drops a record the user edited in FM26/27* (Rui
  Areias, made in FM26, read as a twin of the created Crisanto Rodrigues).

**Rules settled 2026-12-11 (user, Comparativo duplicates and the 29 other countries):**
- *Comparativo duplicates* (green-shaded names: same Player, Country and Team): a
  legend in two files stays in the one with his newer / more work (Helder Lopes,
  Formosinho, Bruno Gama, Lucas Joao, Carrico, Diogo Jota are Portugal's; Luis
  Alberto Spain's; Xabi Alonso and Flo England's); the REAL record is kept over its
  created twin (Rivera, Hangeland); Fabian dropped everywhere. Recorded as `remove`
  in the decisions files; the 20 duplicate rows were deleted from the tab.
- *The Selecoes squad sheet is never matched against* (mostly old data):
  `fm27_sheets.build()` skips it.
- *Club names on the sheets* are Portuguese and transliterated: FC Copenhaga,
  Torpedo Moskva, Krylya Sovetov, Djurgaardens. `Clubs.same` now takes either name
  of "A [B]", collapses dotted initials (S.P.A.L.), maps a few exonyms and lets a
  5+ letter word match a near spelling (ratio 0.8). What no word test sees goes in
  `legends/club_aliases.json` as `{"sheet", "club", "why"}` (HB Torshavn, Varteks).
  Before this, 19 Copenhagen legends were dropped as "at another club".
- *Near spellings of a NAME count at the same club* (`M.near_name`): Cruijff =
  Cruyff, Kuijt = Kuyt, Rivellino = Rivelino, Shovkovskyi = Shovkovskiy. Surname
  with the same first letter and nearly the same, position and nationality not
  clashing (Starkovs is not Isakovs, Pinto is not Pinho). Green, the obs names the
  sheet's spelling.
- *His OWN country's sheet at another club moves him there* (yellow), instead of
  the senior-team drop, which stays for another country's sheet (Toloi): Van der
  Sar (file Juventus, Dutch sheet Ajax), Everton Ribeiro, Alphonso Davies.

- *A legend built a season or two ahead* (2026-12-11, found by the test suite's
  "career past 2026" check, confirmed against Wikipedia): `"shift": {uid: {"years": -1}}`
  in the decisions file, applied by `fm27_finish.shift_record` before anything else
  (dates of birth, contract and loan dates, both grids under the ordered-produced
  rule; retirements, achievements and old values never move). Jorge and Daniel
  Bravo (France) -1, Ingesson and Simplicio (Italy) -2 - the last two are players the
  converter took for staff and moved +10 from FM17.
  `"dob": {uid: {"date": "28/3/1996"}}` sets a date of birth that does not fit the
  career on every `Pdob` change of the record (Jorge, France: 2007 against youth
  seasons from 2009 - created records are not covered by the converter's age guard).

**Rules settled 2026-12-12 (user):**
- *A player the staff test caught.* The converter's `detect_staff` calls any id
  with an N change staff, and NEUI or Npaf/Npdf/Npsf sit on players too.
  `fm27_fix.players_typed_as_staff` takes back a record with 20 or more player
  attributes and no staff ability, reputation or attribute (`ND**`, `Ncra`, `Npta`,
  `Ncrr`, `Nwrr`, `Nhmr`): Alexis Sanchez, Daniel Bravo, Dzeko, Vidal, Ingesson,
  Simplicio, Douglas Costa. The converter is NOT changed: the same test drives its
  staff shift by edition, which the "shift" decisions already make up for. It is
  also why some created careers were never rebuilt (Toulalan, Burgnich).
- *Other Nations has no sheet of its own*, so a player's own country's tab in an
  Avulsos sheet (Malta, Estónia, Bósnia) counts as his own sheet: a listing at
  another club there moves him (yellow) instead of the senior-team drop. 14 moved
  (Debattista to Valletta, Hatunic to Borac). A listing in another country's sheet
  still drops (Armando Sa, Portugal / Folha4).
- *Parked players* (`fm27_part2.py parked`): our files once moved the current
  players of a club that became a legend club to a dummy club - Sporting Clube de
  Arcozelo (8877820) and 2000005223, "Unknown Club (Portugal)" in the name index
  (not FC Infesta, 2398: nobody is parked there). The user's rules (2026-12-13):
  Part 2 as is - internationals, youth caps included, lose the retirement our file
  gave them and go to their youth club; a parked player our file already retired
  and who is no international stays retired. They go through the Part 2 check judged at the club FM27
  has them at (a free agent: club 0, matching none), one dry plan per file in
  `work/part2/<Country>/parked_*`.

**Rules settled 2026-12-15 (user, from the probe of the 29 countries).** Applied by
`scripts/fm27_repair.py`, which runs on the FINISHED files (Part 1 and Part 2 stay as
they are). Scope: all 33 files, Portugal, Spain, Italy and England included.
- *Contract after the club.* Setting a club wipes the contract dates, so every date
  written before the last `Pcti` is lost in the editor (Tevez, Van der Sar; 429
  legends). Joined, signed, expiry and type are written again at the very end.
  No expiry at all, one before mid-2027 (Casco, Francescoli) or one after 2033 (drifted:
  Simplicio, 2038): a new one, the end of
  a season two to four years out.
- *Contract type* (`Pces`): 1 = Full Time, 3 = Youth. Full Time for every player over
  21 on 1 July 2026 whose club is not in the USA (Thomas Muller).
- *No attributes anywhere* (file, FM27, FM26, FM24, FM17): every change is removed
  (Ouaddou). NOT in Portugal: those 64 are Legends Creator skeletons the user fills by
  hand. Where FM24 or FM17 has them: aged 21 or more they are filled from there,
  younger ones are removed (Lars Bender, 14, against FM17's prime attributes).
  `fm27_fix` missed these because it only asked the NEWEST release that has the person
  (FM26 has Bender as staff).
- *A career with no years* (rows on 1900: Poborsky, Mostovoi, Haller, 14 in all) is
  rebuilt (`career`), ending in 2025. The first conversion had no year to anchor them on
  and skipped them, so the birth date in the file is too old and moves with the career
  (Mostovoi read 39). Whoever is not found is listed for the user (Dacroce).
- *A last spell opening on 1/7/2027* on a created legend: the whole record is a season
  ahead and moves back one year, birth date included (Bossio). One decision per player
  (`repair_shift`): on some the birth date is already behind the career (Diouf), and
  then only the career moves.
- *One open spell, at his club.* A club the sheets moved him to leaves the old open
  spell behind: one with no season in the career goes (Van der Sar's Juventus), another
  ends when the new club's begins. Spells with a job other than player go (Simplicio's
  manager rows, left over from FM18).
- *Home-grown* for created legends and staff made players, who start with none: three
  seasons aged 15-21 at a club (B team = parent) and in its nation. Where no club
  reaches three, the club of his youth seasons (Adriano: Flamengo).
- *Division*: a blank one takes his other rows' division at that club, else the one the
  other legends' rows at that club use (3 or more, 60%: Bravo at Nice, River Plate).
- *Names from the index* come glued together ("AdrianoLeite"): a space goes back in.
- *By hand, the user does them*: Edmundo to Vasco, Kimmich, the rest of Jean Gallice.
  Preferred moves (Tevez) cannot be read from any FM database.
- *Club before the type change* (2026-12-17). FM27 employs Sagna at a women's team
  (Banaat, UAE), and the editor refuses to make a man on a women's team's staff a player:
  the change at the head failed, with it every attribute, and only one written after his
  club took. `fm27_repair.py` asks the name index which clubs are women's teams and, for
  the legends at one (11: Sagna, Tyrone Mears, Zenoni, Viviani, Andriuskevicius, Steinar
  Pedersen, Morkore, Zigajevs, Roland Nilsson, Giles Barnes, Shutkov), writes his club
  first, the change to player second, everything else after. The creator has done the same
  since Vellisca (2026-10-09).

**`fm27_finish.py`, the last step** (user's check of ten Spain players,
2026-12-10). Runs after `fm27_purple.py` on every kept player:
- *The spell wins.* Where the career is written in the file (created record, or
  a Clear on both grids), the first row of each club spell carries its Date
  Joined and the last row its Date Left, the rows between neither (Caceres at
  Valencia). A B side with no spell of its own belongs to its parent's spell.
- *Loans.* A spell inside another club's spell is a loan and its rows get On
  Loan (Enrique Montero at San Fernando) - not a B or C side of that club, and
  not two sides of one club inside each other (Real Madrid C in Real Madrid B).
- *B team then first team.* Where the first team's spell opens inside the B
  spell's last season, it starts when he joined the B team and the B spell runs
  to the end of its last season (Etxeberria, the user's own screenshot).
- *Days at club / nation* (`Pdcn`) and *Date When Moved To Based Nation*
  (`PCNj`) from the final spells, as of the season's first day; the nation date
  is the start of his latest unbroken stay there (Caceres: Valencia, not his
  earlier Zaragoza spell).
- *Second names.* Where the Second Name holds several surnames: the one his
  common name uses (Albano Bizzarri, Diego Costa, Javi Guerrero); without one,
  the first surname for a Spanish-speaking nationality and the last otherwise,
  an unknown nationality taking the file's country. Left alone and listed:
  a field that is not a name (author's jokes), four surnames or more, a record
  with no first name. The full name is written if the file had none.
- *Youth players* (born 2005+ or found in a youth tab): caps, goals, youth caps
  and goals 0, debut and first-goal dates cleared, positive PA made negative.
- *Changes FM27 cannot take* (user's probe): the FM24 weight (`Pwes`, shown as a
  failed "Created" row) is dropped; on a record the file creates, a grid edit or
  delete before any row was added there is dropped (Victor Munoz's FM15 favourite
  people); where FM27 has him as a non-player and the author's own type change
  comes after his attribute edits, one type change goes at the head of his
  changes and the author's goes (Gabi).
- *Achievements* are never shifted; one in a season at or after 2026 minus the
  career shift is removed (Gabi 3 of 9). Real records only, FM27's own rows
  (`fm26_achievements` pointed at the FM27 cache).
`fm27_fix` itself, same day: a real player whose career is only a Clear has his
date of birth moved by the seasons between the edition that last set it and
FM26 (Diego Llorente, FM18, +8); a staff record turned player takes its height
from the newest release that had him as a player (Iborra, FM24).

**`fm27_purple.py` in short.** Every REAL record flagged purple ("profile from
FMxx - redo by hand") gets prime season = 2026 - (file DOB year - real DOB
year) and the membership club, the creator runs in fix mode for FM27, and its
changes replace the file's for the properties the creator owns (age, career,
spells, contract, honours, home-grown, type change - type change and retirement
clears first in the file, the rest last). Height, positions, moves, attributes
and personality stay as the file has them. `work/purple/<c>_prepurple.xml` keeps
the file as fm27_fix left it, so a rerun never merges twice; skips and reasons
in `work/purple/<c>_skipped.md`. Only players picked in the run get creator ops.

**Writing the Comparativo (Players tab).**
- `fm27_comparativo_rows.py` claims ONLY rows whose FM27 column (L) is empty: a
  row statused by another country is never touched. For a RERUN of a country
  already written, blank that country's L in a COPY of the grid dump (Editor
  File = the country) and run on the copy: its rows are claimed again, kl.tsv has
  their new statuses and app.tsv only the legends that have no row yet. Compare
  with the live sheet ignoring the appended-row note ("row added by the FM27
  check - may duplicate a row under another spelling"), which existing appended
  rows keep. A legend whose record now sits at another club may fail to reclaim
  his row and reappear in app.tsv: check app.tsv names against the country's
  existing rows before writing (Sarriegi, Spain 2026-12-10).
- Many status changes: write the whole L column at once - a one-column TSV of
  rows 1..last with the new values, uploaded to Drive (converted), copied in as a
  temp tab, one PASTE_VALUES (`fm27_comparativo_reqs.py ... <l_sheet_id>`).
- A big block (hundreds of rows): `fm27_comparativo_xlsx.py` writes the block
  with its G:J colours into an .xlsx (from a G:J format dump of the tab); upload,
  copy in as a temp tab, then appendDimension, last row's format over the block,
  one values paste B:L, one formats paste G:J, setBasicFilter A:L, delete the
  tab. Small blocks: `fm27_comparativo_reqs.py` with the TSV temp tab.
- Uploads use the Drive connector's file reference (`sha256:<hash>:<path>`), so
  nothing is retyped. Read the tab back and compare every written cell with what
  was meant; then trash the Drive temp files.
- Players filter is A:L with NO criteria and no sort; never send sortSpecs. The
  Staff tab's filter hides rows: never copyPaste there, write by address.
- Statuses written 2026-12-10: Spain 120 changed + 89 appended (2679-2767),
  Italy 803 appended (2768-3570), England 48 reclaimed unchanged + 1037 appended
  (3571-4607). The Staff tab was not redone for Spain/Italy/England.

## 6. Known limitations (not converter bugs)

- **Year-only dates don't round-trip.** A row whose match key holds a year-only
  date (exported `0/0/YYYY`, stored as `1/1/1901`+year) can't be matched on
  import, so that op reverts and the row keeps original values. Hits the untouched
  source too. `--flag-year-only` lists them; fix by hand if it matters.
- **Source-authoring gaps.** A changeset may transport a row's dates but not its
  `year` cell (e.g. a manager's playing-history years, set only in the DB). The
  shift correctly moves what the changeset contains; it must **not** invent ops
  the author never made. Fix at source.
- **No cross-edition DB import.** The user edits in one editor (currently FM26)
  throughout; converting "for FM27" just bumps values. There is no FM26→FM27
  database, so failures are never edition/DB coupling.

## 7. Environment notes
- Python: macOS `/usr/bin/python3` (asdf shims fail without `.tool-versions`;
  same for ruby); Windows `py -X utf8` (Python 3.14, the main machine since
  2026-11). `pfs_to_csv.py` and `fm27_comparativo_xlsx.py` need `openpyxl`.
- Reddit URLs are not fetchable from Claude Code — ask the user to paste content.
- Google: the Comparativo, squad sheets and players-for-script sheet are private;
  read and write them through the Sheets/Drive connectors (ids in Claude's
  memory, `CLAUDE.local.md` and `work/squad_sheet_ids.json`). A result too big for the context is
  saved to a file - request a wide range on purpose to get the whole tab on disk.

## 8. Reference identifications (from test files, unverified vs a DBID map)
- Profiles decoded: Maradona @ Napoli (cat 4), Doesburg (cat 4, Dutch GK),
  Haaland @ Man City (cat 1), Navas → Levante (cat 2), Augusto Gama @ Rio Ave
  (cat 3, staff→player), Mourinho Benfica→Chelsea (cat 5), Batteux @ Reims (cat 6).
- **Regenerating a report overwrites hand-written preambles** — keep notes here or re-add.
- Converter validated on: the FM26 single-squad file (+1) and the Portugal FM24
  squad file (50k changes, 808 people + 9 clubs; `--target-season 2025` → mostly
  +2, with ~13 earlier-vintage players auto-given +3/+4/+5 and one 2028 data
  error flagged).
- v2 validated on the Spain FM24 cumulative file (143k changes, 3331 ids → 3005
  people, 208 multi-id, builds FM15–FM24): Adelardo +2, Kempes +7, Puchades +8
  as the user read them; 71,170 values shifted, zero unexpected diffs. Output in
  `FM 26 XML Files/xmls/`, report in `FM 26 XML Files/explanations/`. Confirmed
  in FM26 by the user (Adelardo correct). England FM24 file also converted
  (204k changes, 4243 people, mostly FM18/19 vintage).
- **Duplicates are expected**: a legend first adapted from a real "retired
  player" record that FM later removed was recreated from scratch, so both
  records coexist (e.g. Gordon Banks: real record FM16 vintage + created FM18
  vintage; 21 such name pairs in England). Each converts on its own anchor and
  they converge to the same state. Cleaning them is the next step ("clean while
  importing"), not the converter's job.
- 75 England records carry their whole change list twice verbatim (source
  quirk); editor behaviour on replay unverified.

## 9. Example — converting a new file

Bring any file (single or mixed vintage) to the current 25/26 season, shifting
managers too, and list rows needing a hand-check:

```
/usr/bin/python3 scripts/convert_edition.py \
  "IN.xml" "OUT.xml" --target-season 2025 --shift-staff --flag-year-only \
  --report "OUT.md"
```

Then: ask the user to confirm the manager shift before relying on it; read the
printed offset spread and any ANOMALIES; check `OUT.xml.year-only.txt`; and
validate the output against the source (see §3) before importing.

