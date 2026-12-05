# VampKidsDarkForm

A The Sims 4 mod that gives **child vampires** a Dark Form, the same as adult vampires have, and lets you edit it
in the regular Create-a-Sim.

## Features

https://github.com/user-attachments/assets/47f56cd2-5442-4193-ad4e-79006e498f49

- **Show Dark Form / Hide Dark Form** in the vampire pie menu of child vampires, with the vanilla change animation.
- **Edit Dark Form in CAS** (child vampires): opens the normal full CAS on the Dark Form, so you can change skin, face, eyes, clothes and accessories. Your human form is not touched. The Sim stays selected when you return.
- **Cheat, Shift+Click: Copy Human Form to Dark Form** (any age vampire, needs `testingcheats true`): makes the Dark Form identical to the human form: skin, face, body, genetics, every outfit. It cannot be undone, so keep a backup.

https://github.com/user-attachments/assets/1ef88180-8e3a-4393-914b-f6eec006dbea

This mod does not turn Sims into vampires. It gives existing child vampires a Dark Form.

## Requirements

- The Sims 4 with the Vampires game pack.
- [Lot 51 Core Library](https://lot51.cc/core) 1.43 or newer.

## Install

Copy `VampKidsDarkForm.ts4script` and `VampKidsDarkForm.package` into a folder under `Documents\Electronic Arts\The Sims 4\Mods` (scripts can be at most one folder deep), enable script mods in the
game options, and restart. Building from source: close the game, run `.\install_mod.ps1` (needs Python 3.7 and 3.12).

## Using it

1. Select a child vampire. Open the vampire section of the pie menu.
2. **Show Dark Form** switches to the Dark Form, **Hide Dark Form** switches back.
3. **Edit Dark Form in CAS** opens CAS on the Dark Form. Make your changes and press OK. The Sim comes back in human
   form with the edited Dark Form ready; press Show Dark Form to see it.

## Known limits

- After Edit Dark Form in CAS the Sim is always in human form.
- If you quit the game while inside that CAS session and then remove the mod, the Sim's two forms stay swapped.
- With Super Rascals installed, a child who also has the vanilla Manifested trait may see two Show/Hide entries.
- Adult and teen vampires keep the vanilla CAS toggle; the Edit entry is for children only.
- Mods that force an outfit on a Sim (uniform mods such as Fashion Authority) can interfere: editing the Dark Form
  or switching forms while a forced uniform is on can make one form show the other's look. Take the uniform off
  (put the Sim in a normal outfit) before using Edit Dark Form in CAS.

## Troubleshooting

Everything the mod does is logged to `Documents\Electronic Arts\The Sims 4\vamp_kids_dark_form.log`. Two read-only cheat commands help with bug reports: `vkdf.probe` (a Sim's forms and appearance fingerprint) and `vkdf.probe_menu` (why an entry is or isn't offered). Run them with the Sim selected and attach the log.

## License

Apache License 2.0, see [LICENSE](LICENSE). Development notes are in [docs/DEVELOPMENT.md](docs/DEVELOPMENT.md) and the research in [docs/FEASIBILITY.md](docs/FEASIBILITY.md).
