# XML archive

`fmpt-legends-xml.zip` holds the main XML files of every FMPT Legends edition, one
folder per edition. It is encrypted with AES-256 and needs a password, which is not
in this repository: ask Domingos.

| Folder in the zip | Edition | What is in it |
|---|---|---|
| `FM26/` | FM26 | 33 country files, `FMPT Legends - <Country> - Squads.xml` |
| `FM27/` | FM27 | 33 country files, `FMPT Legends - <Country> - target2026.xml` |
| `FM17/`, `FM18/`, `FM19/`, `FM24/` | older editions | not added yet |

`contents.csv` lists every file with its size and SHA-256 checksum.

To open it, use 7-Zip (Keka on a Mac). Windows Explorer cannot open it.

To update it after the files change, run this and type the password when asked (twice, so a typo
cannot lock the zip):

```
py -X utf8 scripts/xml_archive.py
```

An older edition is added by putting its country files in `FM 17 XML Files/`,
`FM 18 XML Files/`, `FM 19 XML Files/` or `FM 24 XML Files/` at the root of the
repository (git ignores these folders) and running the same command. A build only
takes the files on that computer, so run it where all the editions are.
