# Development notes

Build: `.\install_mod.ps1` (compiles the scripts with Python 3.7 into `dist\VampKidsDarkForm.ts4script`, writes
`dist\VampKidsDarkForm.package` with `build_mod.py`, copies both to the Mods folder; refuses to run while the game is
open). Tests: `py -3.12 -m pytest -q`. The game scripts are in `C:\Games\The Sims 4\Data\Simulation\Gameplay\*.zip`;
`tools\pycdump.py` (run with `py -3.7`, `--dis` for bytecode) reads them.

## How it works

- **Unlock** (`unlock.py`, `interactions.py`, tuning): Show/Hide Dark Form are granted by a buff that only the Manifested
  trait gives, so child vampires never saw them. A hidden buff, injected into `trait_OccultVampire` through Lot 51,
  grants our own child Show/Hide interactions. At tuning load the script adds CHILD to the vanilla Dark Form trait's
  `ages` (idempotent, so it coexists with Super Rascals).
- **Edit in CAS** (`caswap.py`): CAS only edits the human slot for children. Before `sims.exit2cas` the mod swaps the
  tracker's HUMAN and VAMPIRE wrappers and sets `pending_occult_type = VAMPIRE` as a marker (the game persists it across
  the CAS trip). A wrapper around `OccultTracker.post_load` swaps back when it sees child + human form + that marker, and
  a hook on `_SetActiveSimState.on_enter` re-selects the edited Sim (the game's connect data is a namedtuple, so it is
  replaced, not edited).
- **Copy human to dark** (`appearance.py`): copies physical attributes, genetic data (bytes, via the setter) and all
  outfits from the human wrapper to the Dark Form wrapper. Interaction tuned with `cheat=True`, so it is Shift+Click only.
- Pie-menu names come from a generated string table (`build_mod.py`); interaction XML for the two generated entries is a
  template in `build_mod.py`.

## Rules learned the hard way

- Two mods replacing one tuning instance means last-loaded wins. This mod must never replace vanilla instances.
- The wrapper (`tracker._sim_info_map`) is the source of truth for a form; a switch copies it onto the live Sim.
- A failed visual refresh must not abort a data swap; put restores in `finally`.
- All reliance on private fields lives in `appearance.py`, `caswap.py` and `unlock.py`.

## Files

`src/vamp_kids_dark_form/`: `unlock.py`, `interactions.py`, `caswap.py`, `appearance.py`, `commands.py` (read-only
diagnostics), `report.py` (pure helpers), `log.py`. `tuning/`: Show/Hide interaction XML, access buff, Lot 51 injector.
`tools/`: DBPF reader and game-script inspection helpers.
