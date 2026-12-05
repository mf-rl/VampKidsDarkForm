# Development notes (handoff for a new session)

Mod: **VampKidsDarkForm**, a The Sims 4 script mod. Child vampires get Show/Hide Dark Form like adults, the Dark Form
is editable in the regular full CAS, and a Shift+Click cheat copies the human form over the Dark Form. Remote:
`git@github.com:mf-rl/VampKidsDarkForm.git` (private, branch `master`). License Apache-2.0. Player docs: `README.md`.

## Status

Verified in game (with and without Super Rascals, on game 1.129.39.1030, Lot 51 Core 1.43.1):
- Show/Hide Dark Form for child vampires, including children who never had a Dark Form.
- Edit Dark Form in CAS: OK, Cancel, save/reload, started from either form, edited Sim stays selected.
- Copy Human Form to Dark Form cheat, including while in Dark Form.
- Aging a child with an edited Dark Form to teen: skin and genetic data kept, outfits regenerated like the human form.

Not verified / open:
- Edit Dark Form in CAS now uses `pending_occult_type = HUMAN` as marker (was VAMPIRE). Hypothesis: a VAMPIRE pending
  form puts CAS in occult mode and hides CC lacking the vampire flag (user saw many categories missing: teeth, skin
  details, clothing). Not yet confirmed that the change restores that CC. Compare against Modify in CAS on the human
  form and the vanilla adult toggle; if the adult toggle also hides it, it is a property of the CC.
- Aging a child whose Dark Form was never edited; several children in one household; a child with the Manifested trait
  while Super Rascals is installed (may show duplicate Show/Hide entries).
- A uniform-enforcing mod (Fashion Authority) made one form show the other's look when editing/switching while the
  uniform was on. Cause not isolated; documented as a known limit in the README.
- An earlier MCCC age-up freeze disappeared after the user removed most CC and mods; cause never identified.

## Environment and workflow

- Windows. Game: `C:\Games\The Sims 4`. User data, Mods and logs: `C:\Users\mauri\Documents\Electronic Arts\The Sims 4`.
- Python 3.12 runs tests/tooling; Python 3.7 (`py -3.7`) compiles game bytecode. `.ts4script` is an uncompressed ZIP of
  `.pyc` files; `.package` is a DBPF 2.x file written by `build_mod.py`.
- `.\install_mod.ps1` builds and copies to `Mods\VampKidsDarkForm`; it refuses to run while `TS4_x64` is running, so
  close the game first. Tests: `py -3.12 -m pytest -q` (11 tests: build output, generated XML, package round trip,
  report helpers). Game-bound code (everything importing `sims`, `interactions`...) can only be tested in game.
- Log: `Documents\Electronic Arts\The Sims 4\vamp_kids_dark_form.log` (JSON events prefixed `[VKDF]`). Read-only cheat
  commands for bug reports: `vkdf.probe` (forms + appearance fingerprint) and `vkdf.probe_menu` (why our/vanilla entries
  are or aren't offered, plus access buff and `_occult_form_available`). Cheat console: Ctrl+Shift+C, `testingcheats true`.
- Game scripts: `C:\Games\The Sims 4\Data\Simulation\Gameplay\{simulation,base,core}.zip` (Python 3.7 `.pyc`). Read
  them with `py -3.7 tools\pycdump.py <zip> <member> [--dis]`. Vanilla tuning XML is not shipped loose (compiled into
  combined tuning); read it through mods that override it (Super Rascals) or Sims 4 Studio. `tools/dbpf.py` reads
  packages (`types`, `grep`), `tools/pkg_conflicts.py` finds resources defined in several packages,
  `tools/casp_names.py` resolves CAS part ids, `tools/casp_scan.py` and `tools/peek.py` inspect CAS parts/resources.

## Architecture (`src/vamp_kids_dark_form/`)

- `unlock.py`: at tuning load adds CHILD to the vanilla Dark Form trait's `ages` (idempotent, so it coexists with
  Super Rascals).
- `interactions.py`: `ShowDarkFormChildInteraction` / `HideDarkFormChildInteraction` (vanilla change animation, then
  `tracker._occult_form_available = True`, `switch_to_occult_type`, redraw, vanilla manual-form loots);
  `EditDarkFormInCasInteraction` (instant, opens CAS); `CopyHumanToDarkFormInteraction` (`cheat=True`, so listed only on
  Shift+Click). Their tuning-loaded callback registers `unlock` and `caswap.install()`.
- `caswap.py`: edit-in-CAS. `swap_forms` swaps the tracker's HUMAN and VAMPIRE wrappers and resyncs the live Sim;
  `enter_cas` swaps, sets the marker, and runs `sims.exit2cas <sim> <household> <active sim>` through `client_cheat`
  (undoes the swap if that fails); `install()` wraps `OccultTracker.post_load` (swap back when child + HUMAN form + marker)
  and `_SetActiveSimState.on_enter` (re-select the edited Sim by replacing the namedtuple `_client_connect_data`).
- `appearance.py`: `dark_form_wrapper` (creates the form via `_generate_sim_info(VAMPIRE, False)` if missing),
  `copy_human_to_dark`, `refresh_live` (redraw; never raises).
- `commands.py`: the two read-only commands. `report.py`: pure fingerprint/diff helpers (tested). `log.py`: JSON log.
- Tuning (`tuning/`): Show/Hide interaction XML, hidden buff `buff_DarkFormAccess` (its `super_affordances` list our
  interactions), Lot 51 `TuningInjector` snippet injecting that buff into `trait_OccultVampire`. The Edit and Copy
  interaction XML plus the string table are generated in `build_mod.py` (`ENTRIES`, template `CAS_INTERACTION_XML`).
- Our ids: interactions `0xEAA3C0DE00000001` (Show), `...02` (Hide), `...10` (Edit in CAS), `...11` (Copy); buff `...03`;
  Lot 51 snippet `...04`; string table instance `0x00D1CE0000000001`, string keys `0xD1CE0001`, `0xD1CE0002`.
  Adding a granted interaction means: class in `interactions.py`, entry in `build_mod.py`, id in
  `tuning/buffs/dark_form_access.xml`; tests assert these stay consistent.

## How the game works (verified in bytecode and in game)

- **Dark Form is an occult alternative form, not an outfit.** `OccultTracker._sim_info_map` (int keys: 1 = HUMAN,
  4 = VAMPIRE) holds one `SimInfoBaseWrapper` per form with its own physical attributes, outfits and genetic data.
  `switch_to_occult_type` flushes the live outfits into the current wrapper, then copies the target wrapper's physical
  attributes (`copy_physical_attributes(a, b)` copies **b into a**) and outfits onto the live Sim and resends it
  (`resend_physical_attributes`, `resend_current_outfit`, `force_resend_suntan_data`, body-type tracker refresh).
  The wrapper is the source of truth for a stored form. `genetic_data` is `bytes` (use the setter; `copy_genetic_data` merges).
- **Save/load:** `OccultTracker.save` writes every form (human included) into `occult_sim_infos`, plus
  `current_occult_types`, `_occult_form_available` and `pending_occult_type`; `load` rebuilds the wrappers from them
  and, for the current form, overwrites the live Sim from its entry. `post_load` consumes a pending form by switching to it.
- **Toggle:** the trait `trait_OccultVampire_DarkForm` (`149528`) being added/removed drives the switch (`149527` is
  `trait_OccultVampire`, `153867` `trait_OccultVampire_Manifested`, `156397` `trait_OccultVampire_ManualDarkForm`).
  Vanilla interactions: Show `152200`, Hide `152201`, animation `occult_Vampire_DarkForm_Change` (`152203`), pie menu
  category `pieMenuCategory_Vampire` (`154678`), manual-form loots `152266` (add) / `152267` (remove), display-name
  string keys `0xA9C4C425` (Show) / `0xFB2EF892` (Hide).
- **Why children never saw Show/Hide:** the interactions are granted by buff `buff_Vampire_IsVampire` (`149543`), which
  only the Manifested trait gives; they also test age (not CHILD) and `occult_form_availability` (reads
  `_occult_form_available`, False for a Sim without a designed alt form; there is no setter, set the field).
  `Trait.is_valid_trait` rejects ages missing from `trait.ages`, hence the age patch. Super Rascals ("ageunlock") edits
  those same gates by replacing tuning instances `149528`, `152200`, `152201`, `153414`, `150055`, `153867`.
- **The engine already builds a distinct child alt form** (default skin tone `21829`, different facial attributes and
  outfits), so nothing needs generating; the only missing pieces were the unlock and CAS access.
- **CAS:** the client offers only the human form for children (no occult toggle, not tunable from script). It edits the
  HUMAN slot, hence the swap in `caswap.py`. Entering CAS unloads the lot (scripts restart), so the "currently swapped"
  state must persist in the save: `pending_occult_type` survives the trip (the game's own `modify_disguise_in_cas` relies on
  it). The selected Sim after CAS comes from `zone_spin_up_service._client_connect_data.active_sim_id` (a namedtuple,
  `0` at load time), read in `_SetActiveSimState.on_enter`.
- The first human -> dark -> human round trip changes the human form cosmetically (eyebrow colour, regenerated SPECIAL
  outfit); vanilla behaviour, not data loss.

## Rules and pitfalls

- Never replace vanilla tuning instances: two mods replacing one instance means last-loaded wins, which would break Super
  Rascals compatibility. Use Lot 51 injection or runtime patches of loaded tuning classes.
- A failed visual refresh must not abort a data swap; put restores in `finally`.
- `send_pending_update_request_immediate` belongs to `body_type_level_tracker`, not `SimInfo`.
- A copy of a vanilla test is not harmless: the copied `occult_form_availability` test hid Show from every fresh child
  vampire. Prefer the minimum tests.
- Keep reliance on private fields (`_sim_info_map`, `_occult_form_available`, `_generate_sim_info`,
  `_pending_occult_type`, `_client_connect_data`) inside `appearance.py`, `caswap.py` and `unlock.py`; they may break on
  game patches.
- Python text-mode writes can convert CRLF to LF; prefer the Edit tool for source files.
- Back up the save before testing anything that swaps or copies forms.
