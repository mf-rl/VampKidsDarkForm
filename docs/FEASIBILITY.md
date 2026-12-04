# VampKidsDarkForm — feasibility analysis

Date: 2026-12-03. Game: `C:\Games\The Sims 4`, Lot 51 Core 1.43.1 reports game `1.129.39.1030`
(ShadySimDeals was verified on `1.125.59.1030`, so every API below needs a recheck).

## Verdict

**Feasible, in two layers of different confidence.**

| Layer | What it delivers | Confidence |
|---|---|---|
| 1. Unlock | Child vampires can enter and leave Dark Form (interactions, trait, form switch) | High. Already demonstrated by the installed Super Rascals mod |
| 2. Look | Dark Form is visually distinct from the base form for children, without CAS | Medium. Needs a script-built alt form plus appearance modifiers or generated outfits |
| (3. Custom CAS parts / face morphs) | A hand-sculpted child Dark Form | Out of scope for a script/tuning mod. Needs Sims 4 Studio assets |

The CAS UI is age-gated for the occult toggle (client-side, not tunable from here), but the full editor can still
edit a child's Dark Form by swapping it into the human slot while CAS runs (see Milestone 3 result below).

## Probe results (2026-12-03, child vampire "Jade Ramirez", Super Rascals installed)

Measured in game with `vkdf.probe*` (milestone 1). These update the layer 2 assessment above:

- The engine **does** build a distinct alt form for a CHILD. Versus the base form it differs in skin tone
  (`21829` vs `140628`), facial attributes, genetic data and every outfit category. Physique is identical.
  So the "no visible difference" reports are not explained by a plain copy; layer 2 is largely done by
  the engine and the open question is whether the result looks right in game.
- `is_occult_form_available` was already `True` for this Sim, and `_generate_sim_info(VAMPIRE, False)`
  succeeded (or the form already existed; the probe did not distinguish those cases).
- `switch_to_occult_type(VAMPIRE)` works for a child: `current_occult_types` becomes VAMPIRE and
  `trait_OccultVampire_DarkForm` is added; switching back removes it. No exception.
- The tracker's `_sim_info_map` holds both forms (keys are plain ints `1` = HUMAN, `4` = VAMPIRE, not enum
  members) and the vampire form is still stored after save and reload.
- **Side effect:** the first human -> dark -> human round trip changed the human form's outfits (about 32
  characters of part-id repr per outfit, so roughly two parts each) and its genetic data. Genetic data keeps
  changing slightly on every switch; outfits stayed stable after the first round trip. Which parts were
  dropped is unknown (see `tools/casp_names.py` and the part-id dump in `vkdf.probe_switch`).
- Second child vampire (Anaya, never switched before) behaves the same, with the same fixed Dark Form skin
  tone `21829`. The round trip reproducibly alters the human form. Resolved part ids (`tools/casp_names.py`):
  in every outfit the eyebrow part `cuMakeupEyebrows_MedShortMedCurved_Red` (35710) becomes `..._Black`
  (35703), and the SPECIAL outfit is regenerated (e.g. gains `cuTop_SP07TeeDecals_MonsterBrown`). So the side
  effect is cosmetic: re-evaluated eyebrow colour plus a regenerated SPECIAL outfit. Not data loss.
- Dark Form outfits contain the base child head (`cuHead`), different eyebrows, adult-style `yuBodyHair_*Bald`
  parts and many hashed-id parts that are not in the game packages (custom content from the player's Mods).
  No vampire-specific child CAS part appears in the form; the distinctiveness is skin tone + facial attributes.
- Not yet tested: age-up with an existing alt form; the Show/Hide Dark Form pie-menu interactions for kids
  without Super Rascals; animations; a Sim with no pre-existing alt form.

## Milestone 2 result (2026-12-03)

- Missing pie-menu entry explained: Show/Hide Dark Form are granted by buff `buff_Vampire_IsVampire` (`149543`), which
  only `trait_OccultVampire_Manifested` (`153867`) gives. `vkdf.probe_menu` showed the vanilla Show test passes for a
  child, but the interaction is not in `super_affordances`.
- Fix implemented without replacing vanilla tuning: own Show/Hide interactions + hidden buff injected into
  `trait_OccultVampire` through Lot 51.
- **Confirmed in game:** Show Dark Form on child vampire Jade appears, plays the vanilla change animation and switches
  to the Dark Form. The age patch was a no-op there because Super Rascals had already added CHILD.

## Milestone 3 result: editing the Dark Form in the regular CAS (2026-12-04)

The CAS premise above was only half right: the CAS UI has no occult toggle for children, so the stock
Modify in CAS shows the human form even while in Dark Form. But CAS edits whatever is in the HUMAN slot.

- `OccultTracker.save` writes every form (human included) into `occult_sim_infos`; `load` restores each wrapper from
  its entry. A form switch copies the target wrapper's physical attributes and outfits to the live Sim.
- So: swap the HUMAN and VAMPIRE wrappers before `sims.exit2cas`, and CAS edits the Dark Form with the full editor.
- The "currently swapped" state must survive the lot unloading. `pending_occult_type` is persisted by the game across
  the CAS trip (used by its disguise feature, `cas_commands.modify_disguise_in_cas`), so it is the marker. A wrapper
  around `OccultTracker.post_load` swaps back when it sees: child, HUMAN form, pending VAMPIRE.
- **Confirmed in game:** Edit Dark Form in CAS opens CAS on the Dark Form; edits stay on the Dark Form after OK; the human
  form is unchanged; Show Dark Form shows the edited look. Log shows `dark_form_cas_entered` then `dark_form_cas_restored`.
- Pitfall found: `send_pending_update_request_immediate` belongs to `body_type_level_tracker`, not to `SimInfo`. A
  failed visual refresh must not abort the swap, because the data swap has already happened.
- **Also confirmed, without Super Rascals installed:** the age patch ran for real (`dark_form_trait_ages` with
  `"changed": true`), Show/Hide and the CAS edit work, Cancel in CAS leaves a clean human Sim, an edit made while in
  Dark Form lands on the Dark Form, and the result survives save and reload. This mod does not create child vampires;
  it only gives existing ones Dark Form.
- The earlier skin-tone cycling interactions were dropped: a menu cannot offer what the CAS editor does.

## How Dark Form works (verified in game bytecode and tuning)

Source: `Data\Simulation\Gameplay\simulation.zip` (Python 3.7 `.pyc`), the packaged tuning of the
installed Super Rascals mod (which overrides the vanilla XML), and combined tuning in
`GP04\SimulationFullBuild0.package`. Tools in `tools/` reproduce all of this.

1. **Dark Form is an occult alternative form, not an outfit.** `sims.occult.occult_tracker.OccultTracker`
   keeps `_sim_info_map: {OccultType: SimInfoBaseWrapper}`. The vampire entry is a full second SimInfo
   with its own physical attributes and its own outfit list. `_switch_to_occult_type_internal` swaps
   outfits, copies shared attributes, re-evaluates appearance modifiers and resends the Sim.
2. **The toggle is trait-driven.** `SimInfoWithOccultTracker.add_trait(current_occult_trait)` calls
   `occult_tracker.switch_to_occult_type(VAMPIRE)`. The trait is `trait_OccultVampire_DarkForm`
   (instance `149528`, `0x24818`); `trait_OccultVampire` is `149527`. Removing it returns the Sim to
   `HUMAN`. The same switch also runs from `SwitchOccultElement` and from posture entry/exit events.
3. **Player entry points.** `si_Vampire_ShowDarkForm` (`152200`) and `si_Vampire_HideDarkForm`
   (`152201`) play animation `occult_Vampire_DarkForm_Change` (`152203`), then at xevt 101 run loots
   `loot_OccultVampire_ShowDarkForm_Actor` / `HideDarkForm_Actor` and a manual-form buff
   (`trait_OccultVampire_ManualDarkForm` = `156397`, `buff_Vampire_Hidden_ManualDarkForm`).
4. **Persistent availability flag.** `OccultTracker._occult_form_available` (saved in
   `PersistableOccultTracker`) is read by `OccultFormAvailabilityTest`, which both Show/Hide
   interactions use (`<V t="occult_form_availability"/>`). It is False when the Sim has no designed
   alt form. There is no setter, only the property `is_occult_form_available`, so the field must be
   set directly.
5. **Where children are blocked.** Super Rascals' "ageunlock" package edits exactly these, which
   tells us the vanilla gating list:
   - `ages` list of `trait_OccultVampire_DarkForm` and `trait_OccultVampire_Manifested`
   - `sim_info` `ages` test in both Show/Hide interactions' `test_globals`
   - `testSet_Vampires_Manifested`
   - the age-up loot `loot_Trait_Vampire_AgeUpChild` (renamed from `AgeUpTeen`)
6. **Appearance is not tuned per age on the trait.** `trait_OccultVampire_DarkForm` has no appearance
   modifiers. The look comes from the alt-form SimInfo itself (player-designed in CAS, defaults from
   the C++ `generate_occult_siminfo`).

## Why existing kid-vampire mods show no difference

Super Rascals unlocks the interactions and trait for CHILD. Its author reports that the child Dark Form
no longer differs from the normal form. Consistent with the above: the alt form exists only as a copy
of the base form, because nobody can design it in CAS for a child. So layer 1 is solved, layer 2 is the
real work of this mod.

## Options for layer 2 (look)

| Option | Mechanism | Pros | Cons |
|---|---|---|---|
| A. Appearance modifiers | Buff/trait applies `SetCASPart`, `RemoveCASPart`, `RandomizeSkintoneFromTags`, `GenerateOutfit` (`buffs.appearance_modifier`) while `trait_InDarkForm`/DarkForm is active | Tuning-only, save-safe, reverts on exit, age-agnostic API | Only existing CAS parts are usable. GP04 has child vampire eye colors (`cuMakeupEyeColor_Vampire*`, about eight). Fangs and face shape are probably morphs and not reachable |
| B. Uniform-style outfits (your idea) | Dark Form SimInfo owns its outfits. Generate/set a dedicated child outfit through the same outfit-generator machinery that careers and school uniforms use (`sims.outfits.outfit_generator`, `SimInfoBaseWrapper.generate_outfit`) | Gives an unmistakable look (dark clothing, accessories) with existing parts | Clothing only, not face or skin. Must apply in the alt form's wrappers, per outfit category |
| C. Script-built alt form | On first Dark Form entry, `_generate_sim_info(VAMPIRE, generate_new=True)` then apply A and B to that wrapper, set `_occult_form_available = True` | Same code path adults use for save/load | Private API. C++ `generate_occult_siminfo` behavior for children is unknown and must be probed |
| D. Copy sculpts from an adult dark form | Read facial attributes from a premade adult vampire's alt form and graft onto the child | Could add real vampire face changes | Fragile protobuf work, ages scale differently, uncanny risk. Stretch goal |
| E. Custom CASP/GEOM package | New child dark-form parts | Full control | Requires Sims 4 Studio asset authoring, outside this toolchain |

Recommended: **C + A + B**. Do D and E only if the result is not distinct enough.

## Technical risks and unknowns (need live probes)

1. `generate_occult_siminfo` / alt-form generation may fail or be a no-op for CHILD. Probe first.
2. Dark Form change animation and the `trait_InDarkForm` ASM parameter (idle, walk) may lack child clips,
   which would show as a T-pose or missing idle. Super Rascals suggests the toggle works, but this is
   unverified for the current patch.
3. Aging a kid out of Dark Form: `apply_occult_age` maps wrappers per age. Verify child-to-teen with the
   alt form already created, in particular outfits and appearance modifiers.
4. Save/load: `save()` writes each wrapper to `occult_sim_infos`. Verify a child alt form survives reload.
5. Multiplayer-of-mods conflict: Super Rascals fully replaces tuning instances `149528`, `152200`, `152201`,
   `153414`, `150055`, `153867`. Two mods replacing one instance means last-loaded wins. Our mod must not
   replace those. Prefer Lot 51 injection (it has `inject_to_traits`, `test_injection` add/replace tests,
   `inject_to_affordances`) or a runtime patch of the loaded tuning classes, and must work with or without
   Super Rascals.
6. Autonomy: vanilla Hide Dark Form is autonomous (`allow_autonomous True`). Child Sims could flip form
   on their own after the unlock. Check that is acceptable.
7. Patch fragility: all of this relies on private fields (`_occult_form_available`, `_sim_info_map`,
   `_generate_sim_info`). Isolate in one adapter module, as ShadySimDeals does.

## What to reuse from ShadySimDeals

Reuse as-is or nearly:

- `build_mod.py`: dependency-free DBPF writer, STBL builder, SimData builders for trait/buff, DST5 icon
  pipeline (`tools/directxtex/texconv.exe`), `.ts4script` build via `py -3.7` and `py_compile`
- `install_mod.ps1` (build, close-game guard, copy, clear `localthumbcache.package`)
- `tuning/snippets/lot51_phone_injector.xml` pattern for `TuningInjector` (Core 1.43.1 is installed)
- Architecture rule: all version-sensitive game calls in `sims4_adapters.py`, domain code pure and testable
- Test style: `pytest` with fake game objects, `pyproject.toml` layout, `DEVELOPMENT.md` live-verification checklist
- Resource ID scheme: private instance range, for example `0xEAA2...`

Not reusable: pricing, orchestrator, transaction state machine, rabbit holes, pickers, sale consequences.

Note: game tuning XML is not shipped as loose resources. It is compiled into combined tuning. To read vanilla
XML, use a mod that overrides it (Super Rascals) or Sims 4 Studio export. Do not copy third-party tuning
files into this repo.

## Proposed milestones

1. **Probe mod** (`ts4script` only): a cheat command that, for the selected child vampire, prints
   `current_occult_types`, `occult_types`, `is_occult_form_available`, `_sim_info_map` keys, and tries
   `_generate_sim_info(VAMPIRE, True)` inside try/except. Answers risks 1, 4 and 5 before any content work.
2. **Unlock without overriding vanilla tuning**: runtime patch or Lot 51 injection for the five gating points,
   plus `_occult_form_available = True` for child vampires.
3. **Look**: appearance modifiers (child vampire eyes, skin) on the DarkForm trait, then dark-form outfit generation.
4. **Verification checklist** on the current patch, then decide about D and E.

## Tooling in this repo

- `tools/dbpf.py`: read DBPF packages (`types`, `grep`)
- `tools/pycdump.py`: dump names/strings from game `.pyc` (run with `py -3.7`; add `--dis` for bytecode)
- `tools/casp_scan.py`, `tools/peek.py`: CAS part and resource peeking

## Fresh child vampire, no Dark Form yet (2026-12-04)

A second child ("Deborah", aged down with MCCC) had `form_available: false` and only the human form stored. The
Show entry copied the vanilla `occult_form_availability` test, so it was hidden; the first child only passed it because
the earlier probe commands had set the flag. Fixed by dropping that test and the Manifested exclusion from our Show/Hide
(vanilla offers children no entry at all without Super Rascals, so Manifested kids need ours too). Our Show sets
`_occult_form_available` itself. With Super Rascals installed a Manifested child may see both entries (cosmetic).
Confirmed in game: Show, Hide and Edit Dark Form in CAS all work on that Sim; `vkdf.probe_menu` now reports our own
entries and the access buff (`vkdf_access_buff`, `vkdf_show`, `vkdf_hide`, `vkdf_cas`).
