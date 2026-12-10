# Handoff - FM27 conversion of FMPT Legends (2026-12-11)

Read this first, then `CLAUDE.md` (§2 for how the user wants the work done, §5g
to §5j for the FM27 rules) and `README.md` (every command). The older handoff
notes (`HANDOFF-resume.md` and the others) cover the FM26 conversion and are
history.

## What the project is doing now

The 33 country files of FMPT Legends were converted from FM26 to FM27 (a
uniform +1 year, `convert_edition.py --offset 1 --from-season 2025`) into
`C:\DBC\FMPT\FM 27 converted files\`. Each country then goes through two parts:

- **Part 1** (`scripts/fm27_fix.py`, `scripts/fm27_purple.py`, then
  `scripts/fm27_finish.py`): fix the
  file against the FM27 database, decide which legends stay, give each one a
  status, and write the statuses to the Comparativo sheet.
- **Part 2** (`scripts/fm27_part2.py`): clean the FM27 squads of the country's
  legendary clubs (more than 10 legends): place, send to the youth club, or
  retire every current player with 5 or fewer changes.

## Where each country stands

| Country | Part 1 file | Comparativo | Part 2 |
|---|---|---|---|
| Portugal | done, validated in the editor | written (Players and Staff) | done, all 46 clubs |
| Spain | done | written; statuses refreshed and 89 rows added 2026-12-10 | done (2026-12-08) |
| Italy | done | written 2026-12-10 (803 rows, 2768-3570) | not started |
| England | done | written 2026-12-10 (48 rows reclaimed, 1037 added, 3571-4607) | not started |
| Germany, Argentina, Brazil, France, Netherlands, then the rest | converted only | - | - |

The Staff tab was not redone for Spain, Italy or England.

## Done 2026-12-10/11

- `scripts/fm27_finish.py`, the last step of Part 1 (after the user checked ten
  Spain players): spells drive row dates, loans flagged, B team then first team,
  days at club/nation and the based-nation date, second names by naming custom,
  youth international data cleared and PA made negative, achievements past the
  hypothetical shift removed, and the changes FM27 rejects dropped (weight, grid
  edits before any row, type change after attributes). Run on all four countries.
- Matching across clubs now checks nationality and position (Aldair, Nene); the
  file with FM26 edits, then the most changes, owns a shared person (Van
  Hooijdonk to Portugal); FM26-edited records are never old twins (Rui Areias).
- Nationality never from the name index (it is the club's country); the sheets'
  FIFA codes and Portuguese names are read. User verdicts in the decisions files.
- Portugal, Spain, Italy, England rerun; Comparativo statuses refreshed.

## Done 2026-12-09/10

- Senior-team rule: a legend the squad sheets list at another club, in a senior
  tab (Atual or Histórica) with a matching nationality, is dropped (Toloi).
  One-word names, free-agent tabs and rows with no club do not count (Paulinho
  stays held).
- "Edited in FM24" no longer counts the converter's own build stamps, so about
  115 old records are no longer held as protected (Cheryshev is now dropped).
- Purple run: players whose career or date of birth was set in FM26 keep
  fm27_fix's version (14 in Portugal, Sérgio China excepted); the creator's
  missing date of birth no longer wipes the file's own (41 players, Josué).
- The user approved the 24-player probe (`creator/out/fm27_probe/purple_sample_all.xml`).
- Code committed (93b9a1a); the pipeline scripts that lived in `work/` moved to
  `scripts/`; README rewritten as a runbook; CLAUDE.md §2 and §5j added.

## Next steps, in order

1. **The user checks Spain, Italy and England in the FM27 editor.** Wait for
   their findings, then ask about the doubtful cases before changing anything.
2. **Part 2 for Italy, then England** (`fm27_part2.py clubs/plan`; show the user
   `plan.txt` before `xml/youth/pfs`).
3. **Next country: Germany**, then Argentina, Brazil, France, Netherlands and
   the rest, biggest first. Full Part 1 then Part 2 each. Re-export that
   country's squad sheet first.
4. After every country: the delete-later run (`legends/part2_delete_later.json`)
   and the creator on all the Part 2 players-for-script rows.
5. The Staff tab of the Comparativo for Spain, Italy and England.

## Open questions and doubts to raise with the user

- Settled 2026-12-10: Valdés back at Barcelona (row 28 purple), Samu Aghehowa
  and Gaizka Larrazabal belong to the Portugal file (row 1147 green again, Spain
  rows 2352 and 2669 dropped), Iván Helguera Bujía kept (row 2445) and the created
  Borja record removed (row 2446).
- Joaquim Rifé (Spain): paired with row 930 and given PA -8 by the user's
  decision (green). The row itself still reads CA 114 against his 144.
- **One-word names held by the sheets at another club** (Casemiro, Neymar,
  Joelinton, Jorginho, Juanfran, Rodri, Mané, Sergio, Toño, Danilo, Neto,
  Maurício): held orange; some are clearly real moves the user can confirm.
- Second nationalities in FM27 are not decodable, so the nationality test uses
  the file, the FM27/FM26 main nationality and the name index only.

## Things that bit before (do not repeat)

- Never set a basic filter with sortSpecs on the Comparativo while writing, and
  never paste into the Staff tab (its filter hides rows).
- Never write to `FM 27 converted files/old`.
- Never run the creator, `fm27_purple.py`, `fm27_fix.py`, Part 2 or the
  Comparativo builders at the same time.
- After any `fm27_fix.py` rerun, run `fm27_purple.py <Country> --no-creator`,
  or the purple rebuilds are lost.
- A grid write's old values must chain: rewriting a value means rewriting every
  later `olvl` that quotes it (CLAUDE.md §5f).
- The repository is public: no spreadsheet ids or personal data in git.
