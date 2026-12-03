# Save check — are the legends in an FM27 save created correctly?

Status: **planned, not built.** Decisions made on 2026-12-03; the format notes come from one
test save (`Grenoble Foot.fm`, mid-season). We are waiting for a proper test save from the user.

## What it checks (user, 2026-12-03)

For every legend in the squad sheets:

1. **Exists:** the legend is a person in the save, with no silent drops such as the created-record
   `nwui` collision.
2. **Right club:** the legend is in the squad of the club the sheet puts him in.
3. **Right position:** the save's position matches the sheet's `Posicao`.
4. **No missing season:** his playing history in the save has no gap between seasons.

**Source of truth:** the squad Google Sheets in the Drive folder, read the way
`scripts/fm27_sheets.py` reads them (export to `work/squad_sheets/*.xlsx`, then
`work/all_sheet_players.json`). It is not the converted XML or `fm27_status.csv`.

## How it runs

- On **Windows**, as `py scripts/fm27_save_check.py "<save>.fm"`. It needs `py -m pip install zstandard`.
- **Output:** a CSV report (one row per legend: sheet, tab, name, club, status, detail) plus a
  short pass/fail summary in the terminal. A Comparativo column can come later.
- **Test save:** the user will provide one. It must be a new game with the FMPT files loaded,
  saved on day 1 before anything is simulated, so transfers and retirements don't show up as errors.

## Save format (verified on the Grenoble save)

- **File:** `02 01 "fmf."` header, then **many Zstandard frames**. The main frame is at offset 9159
  (about 420 MB unpacked) and about 10k small frames follow it. The `zstd` CLI stops after the first
  few frames, so decompress frame by frame with python `zstandard`.
- **Save summary** (near the start): manager name, club name, club id, and the displayed squad
  (11 full names, then short names, then one byte per name = shirt number). This is **not** the full
  squad: in the Grenoble save it left out the backup goalkeeper.
- **Person record:** `index:u32 uid:u32 uid:u32`, with the uid written twice (like `dbid dbid` in the
  release DB). Real players keep their database uid (Olliero 85128716). People that are new in the
  save have uids of 2000000000 and up.
- **Names:** inline blocks `02 <uid> 02 ff ff ff ff <len> first <len> surname` map uid to name
  (about 21k in the Grenoble save). The save also has first-name and surname tables
  (`len, string, id`), but real players are not named through them.
- **Team squad list:** `team_id:u32 team_id:u32 ... count:u16`, then `count` person **indexes**
  (u32, not uids), then two more indexes (probably captain and vice-captain). Grenoble's senior
  squad was team id 851, with 25 players. A second team with id 852 sits right after it
  (probably the reserves).

## Still to work out on the test save

- **Created legends:** how an `ADDR` record's `nwui` (created legend) maps to its uid in the save.
- **Club link:** how a team id (851) links to the club name. The summary showed 852 next to "Grenoble".
- **Position** field in the person record.
- **Playing history** rows in the save (compare with the `pl_hist` layout in `creator/fm26_history.py`).
