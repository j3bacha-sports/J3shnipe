<img src="assets/j3sports.png" width="160" alt="J3 Sports">

# J3Sports

One launcher for sports games on Linux with an AMD Radeon card. It comes with **J3shnipe**, a build that plays your own copy of NHL 27 (PPSA34063, version 01.003.001).

## Start

1. Open `J3Sports.sh`.
2. Press **Choose folder** and pick your game folder: the one that holds `eboot.bin`.
3. Press **Play**. The first start and the first match stutter while shaders are built.

## Needs

- A 64-bit Linux with current AMD Vulkan drivers (Mesa). FSR 4 needs a Radeon RX 9000 card.
- Python 3, PyGObject and GTK 4. On Arch or CachyOS: `sudo pacman -S python-gobject gtk4`

If `J3Sports.sh` does not open after a download as a ZIP file: `chmod +x J3Sports.sh j3shnipe_emu tools/keepawake`

## Folders

| Where | What |
|---|---|
| `j3shnipe_emu`, `cfgGlobal.json` | the J3shnipe build and its settings |
| `launcher/` | J3Sports |
| `games/mlb26/`, `games/ufc6/` | MLB The Show 26 and UFC 6: only their pages so far, NHL 27 is the one you can play |
| `source/` | the source code of J3shnipe |
| `data/j3shnipe/run/_SaveData` | your saves (made on the first start, never uploaded) |
| `data/j3shnipe/run/_PipelineCache` | the shader cache (never uploaded) |
| `data/j3shnipe/logs/game.log` | the log of the last game (never uploaded) |

This folder can be moved anywhere. The game itself is not included: its pictures in the launcher come from your own game folder.

J3shnipe stands on the work of others: see [THANKS.txt](THANKS.txt) and the folder `licenses`.
