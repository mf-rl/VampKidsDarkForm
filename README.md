# VampKidsDarkForm

Planned The Sims 4 mod: give vampire **children** a Dark Form like adult vampires have.

Status: working in game. Child vampires can show/hide Dark Form and edit it in the regular full CAS. See
[docs/FEASIBILITY.md](docs/FEASIBILITY.md) for the findings and how Dark Form works in the game scripts.

## Milestone 3: edit a child's Dark Form in the regular CAS (confirmed in game)

CAS offers only the human form for children (no occult-form toggle). The pie-menu entry **Edit Dark Form in CAS**:

1. Swaps the stored HUMAN and VAMPIRE forms, puts the Sim in human form, and sets `pending_occult_type = VAMPIRE`
   as a marker. The game already persists that field across the CAS trip (its own disguise feature uses it).
2. Opens the normal `sims.exit2cas`, which now edits the Dark Form data (skin, face, eyes, clothes, accessories).
3. On return, a wrapper around `OccultTracker.post_load` finds the marker (child vampire, human form, pending
   VAMPIRE), swaps the forms back and clears it. The Sim ends in human form with the edited Dark Form ready.

Known limits: the Sim always returns in human form; if the game is quit during CAS and the mod is then removed,
the forms stay swapped; adults keep the vanilla CAS toggle. `vkdf.swap` is a debug command that does the swap by hand.

## Milestone 2: child Show/Hide Dark Form (confirmed in game)

Requires Lot 51 Core Library 1.43+. Replaces no vanilla tuning, so it can sit next to Super Rascals.

- Root cause found by probing: Show/Hide Dark Form are granted by the buff `buff_Vampire_IsVampire`, which only
  `trait_OccultVampire_Manifested` gives, so child vampires without that trait are never offered them.
- `buff_DarkFormAccess` (hidden) grants our own `Show Dark Form` / `Hide Dark Form` interactions (CHILD only, and
  not for Sims that already have the Manifested trait, who get the vanilla entries). Lot 51 injects the buff into
  `trait_OccultVampire`.
- The interactions play the vanilla change animation, then switch form with the same tracker calls the probe used,
  and apply the vanilla manual-form loots.
- At tuning load the script adds CHILD to the vanilla `trait_OccultVampire_DarkForm` `ages` (idempotent).
- Log events (`dark_form_trait_ages`, `dark_form_switched`, ...) go to `vamp_kids_dark_form.log`.

## Milestone 1: probe mod

Script-only cheat commands that answer the open risks in the feasibility doc. Select (or pass the id of)
a **child vampire** and run in the cheat console (`Ctrl+Shift+C`, needs `testingcheats true`):

| Command | Effect |
|---|---|
| `vkdf.probe [sim_id]` | Read-only. Occult state plus an appearance fingerprint of the current and stored forms |
| `vkdf.probe_generate [sim_id]` | Creates the VAMPIRE alt form if missing and reports whether it differs from the current form |
| `vkdf.probe_switch [sim_id]` | Forces form available, enters VAMPIRE form, fingerprints, returns to HUMAN |
| `vkdf.dark_on [sim_id]` / `vkdf.dark_off [sim_id]` | Enter or leave VAMPIRE form and stay there, to inspect the Sim visually |
| `vkdf.probe_menu [sim_id]` | Read-only. Asks the game whether Show/Hide Dark Form pass their tests and are offered to this Sim |
| `vkdf.probe_provider [sim_id]` | Read-only. Finds which traits/buffs grant Show Dark Form and whether this Sim has them |

Output goes to the console and to `Documents\Electronic Arts\The Sims 4\vamp_kids_dark_form.log`.

Suggested run: `vkdf.probe` -> `vkdf.probe_generate` -> `vkdf.probe_switch` -> save, reload, `vkdf.probe`
(does the alt form survive?) -> age the kid up and `vkdf.probe` again. Back up the save first; the
mutating commands call private game APIs.

Install: close the game, run `.\install_mod.ps1` (builds with Python 3.7 and copies to
`Mods\VampKidsDarkForm`). Tests: `py -3.12 -m pytest -q tests`.

## Shift+Click cheat: copy human form to Dark Form

With `testingcheats true`, Shift+Click a vampire Sim and choose **Copy Human Form to Dark Form** (any age). The Dark
Form then matches the human form exactly: skin, face, body, genetics, every outfit. It cannot be undone, so keep a
backup. A Sim in Dark Form stays in Dark Form and the look refreshes.
