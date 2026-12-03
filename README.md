# VampKidsDarkForm

Planned The Sims 4 mod: give vampire **children** a Dark Form like adult vampires have.

Status: research. See [docs/FEASIBILITY.md](docs/FEASIBILITY.md) for the verdict and how Dark Form
works in the game scripts.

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
