<img src="assets/j3sports.png" width="160" alt="J3 Sports">

# J3Sports

One launcher for sports games on Linux with an AMD Radeon card. It comes with three builds that play your own copies:

- **J3shnipe**: NHL 27 (PPSA34063, version 01.003.001)
- **MLB The Show 26** (PPSA30630, version 01.018.000)
- **EA Sports UFC 6** (PPSA23566, version 01.005.000)

## Start

1. Open `J3Sports.sh` and pick a game on the left.
2. Press **Choose folder** and pick your game folder: the one that holds `eboot.bin`.
3. Press **Play**. The first start and the first match stutter while shaders are built.

## Needs

- A 64-bit Linux with current AMD Vulkan drivers (Mesa). FSR 4 needs a Radeon RX 9000 card.
- Python 3, PyGObject and GTK 4. On Arch or CachyOS: `sudo pacman -S python-gobject gtk4`

If `J3Sports.sh` does not open after a download as a ZIP file: `chmod +x J3Sports.sh j3shnipe_emu tools/keepawake games/mlb26/kyty_emulator games/mlb26/tools/keepawake games/ufc6/j3shnipe_emu`

## Folders

| Where | What |
|---|---|
| `j3shnipe_emu`, `cfgGlobal.json`, `patches/` | the J3shnipe build and its settings |
| `launcher/` | J3Sports |
| `games/mlb26/` | the MLB The Show 26 build and its settings |
| `games/ufc6/` | the UFC 6 build and its settings; `ufc-settings.txt` holds the game's own settings that are changed, one per line |
| `source/` | the source code of the three builds |
| `data/j3shnipe/run/_SaveData` | your saves (made on the first start, never uploaded) |
| `data/j3shnipe/run/_PipelineCache` | the shader cache (never uploaded) |
| `data/j3shnipe/logs/game.log` | the log of the last game (never uploaded) |

MLB keeps its saves, shader cache and log the same way in `games/mlb26/data/kytyps5`, UFC 6 in `games/ufc6/data/j3shnipe`.

MLB's neural rendering needs files that are not included. Without them the game runs normally and those switches do nothing.

This folder can be moved anywhere. The game itself is not included: its pictures in the launcher come from your own game folder.

All three builds stand on the work of others: see [THANKS.txt](THANKS.txt) and the folder `licenses`.
