# ADR-042: RPG Maker Mod ZIP, Full-Restore Uninstaller and Desktop UI

- **Status:** Accepted / Implemented (2026-12-20)
- **Related:** ADR-024, ADR-037, ADR-038, ADR-041

## Context
1. `rpgm export-lang` left a loose `patch/www` folder. Ren'Py already produced a `.zip` with `Thai_mod_Uninstall.exe`.
2. The user wants uninstalling to return the game to the state "never patched and never opened".
3. Typing `python atf.py ...` is not usable for ordinary users.

## Decision
1. **`rpgm package`** = `export-lang` + `rpgm/mod_packager.py`. The exe build and zip step are shared with Ren'Py (`core/mod_zip.py`). A failed exe build stops RPGM packaging; Ren'Py still only warns.
2. **Originals** are stored once in `<output_dir>/backups/rpgm_original/`. A game file that is already patched is never taken as an original; without a stored copy, packaging stops and asks for `--orig-dir`.
3. **`--orig-dir`** (a freshly extracted, never opened game) adds the full file listing, so the uninstaller can also recognise files the game created while playing.
4. **Uninstaller choices:** Yes = full restore (patch, saves, settings, NW.js profile); No = remove the patch, keep saves; Cancel is the default button. Unknown extra files are listed and need a second confirmation.
5. **Never deleted:** `.zip` files, and NW.js profiles that use an engine default name (shared between games).
6. Originals are hash-checked and restored before anything is deleted. The marker file goes last, so a blocked uninstall can be repeated.
7. **UI** (`ATF.bat` / `atf.py ui`): tkinter, no new dependency. Every button runs an existing `atf.py` command, so the UI has no pipeline logic. `setup --auto <game> <out>` creates a project without questions, one manifest per game in `data/manifests/`.

## Consequences
- Self-deletion passes the path through an environment variable and gives up after 60 seconds. The old Ren'Py `.bat` was UTF-8 without a code page, so it could loop forever in folders with non-ASCII names.
- Unsigned PyInstaller executables can trigger antivirus or SmartScreen warnings.
- Tested with invented MV and MZ folders only, not in a running game.
