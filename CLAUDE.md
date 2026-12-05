# VampKidsDarkForm

The Sims 4 script mod (Dark Form for child vampires). Read `docs/DEVELOPMENT.md` first: status, open items, architecture,
verified game internals, workflow and pitfalls. `README.md` is player-facing, `CHANGELOG.md` lists releases.

Essentials: close the game before `.\install_mod.ps1`; tests with `py -3.12 -m pytest -q`; never replace vanilla tuning
instances; game-bound code can only be verified in game, so ask the user to test and read
`Documents\Electronic Arts\The Sims 4\vamp_kids_dark_form.log` yourself.
