<img src="assets/j3sports.png" width="160" alt="J3 Sports">

# J3Sports

One launcher for sports games on Linux. It is tuned on AMD Radeon cards and has first support for NVIDIA cards (not tested on one yet). It comes with three builds that play your own copies:

- **J3shnipe**: NHL 27 (PPSA34063, version 01.003.001)
- **MLB The Show 26** (PPSA30630, version 01.018.000)
- **EA Sports UFC 6** (PPSA23566, version 01.005.000)

New here: [README - NEW INSTALL.txt](README%20-%20NEW%20INSTALL.txt). Already have J3Sports or the beta: [README - UPDATING.txt](README%20-%20UPDATING.txt).

## Start

1. Open `J3Sports.sh` and pick a game on the left.
2. Press **Choose folder** and pick your game folder: the one that holds `eboot.bin`.
3. Press **Play**. The first start and the first match stutter while shaders are built.

An older J3Sports or J3sportsbeta folder on this PC: leave it beside this one until NHL 27 has been started here once. Your saves and shaders are taken over at that start. Check your saves in the game, then delete the old folder.

## Needs

- A 64-bit Linux, fully up to date (glibc 2.44 or newer), with current graphics drivers: Mesa for AMD, or the NVIDIA driver, 580 or newer. FSR 4 is for Radeon RX 9000, and can be tried on RX 6000 and 7000, where it costs more speed; FSR 3, with frame generation, is for every card. On cards with 12 GB or less, close the browser and video programs before you play: they use the card's memory too.
- Python 3, PyGObject and GTK 4. On Arch or CachyOS: `sudo pacman -S python-gobject gtk4`

If `J3Sports.sh` does not open after a download as a ZIP file: `chmod +x J3Sports.sh j3shnipe_emu tools/keepawake tools/j3link games/mlb26/kyty_emulator games/mlb26/tools/keepawake games/ufc6/j3shnipe_emu`

## NVIDIA cards

Not tested on a real NVIDIA card yet: a log from your first match helps a lot (see [If something is wrong](#if-something-is-wrong)). NHL 27 is the most ready for it. MLB and UFC 6 only start with lighter settings, and still miss a shader setting that NHL 27 uses on NVIDIA, so they may show picture errors.

**First start of NHL 27:** the launcher sees the card and chooses safe settings: FSR 2, 60 fps, no HDR. Leave them for the first match, then change one thing at a time: first 120 fps, then HDR.

**First start of MLB and UFC 6:** on every card except a Radeon RX 9000 with 16 GB they start lighter. MLB: no Maximum graphics, frame generation, neural rendering, HDR or ray traced shadows, 60 fps, and on NVIDIA no FSR. UFC 6: no ray traced lighting, and simpler hair for the referee and the corner. Settings you saved before stay as they are.

**DLSS is not in this download.** It needs files from NVIDIA that we do not include, so the launcher does not list DLSS, and NVIDIA's own frame generation is missing with it. Use FSR 2 or FSR 3 instead. FSR 3 is AMD's, is made for NVIDIA cards too, and has frame generation.

| | RTX 20 and 30 | RTX 40 | RTX 50 |
|---|---|---|---|
| FSR 2, FSR 3, FSR 3 frame generation | yes | yes | yes |
| NVIDIA Reflex: newer input in each frame | yes | yes | yes |
| NVIDIA Smooth Motion: the driver makes pictures | no | yes | yes |
| DLSS and DLAA (not in this download) | yes | yes | yes |
| DLSS frame generation (not in this download) | no | 2x | up to 4x |

- The launcher hides what your card cannot do: Smooth Motion on RTX 20 and 30, and the 3x and 4x choice on everything before RTX 50.
- Use Smooth Motion or frame generation, not both.
- With 10 GB of card memory or less, like many RTX 3080: close browsers and video programs before you play.
- Resizable BAR: the launcher shows on the Game page, under This PC, whether it is on. RTX 30 cards may need an update of the card's own BIOS for it, from the card's maker.
- If the card or driver refuses something, the game goes on without it and says why in the log (lines with NHL27DLSS, NHL27NVFG and REFLEX).
- On a 32:9 screen the picture is 16:9 with black bars at the sides.

## Splinter Edition (motion rig)

On the Play page of NHL 27. It sends the controller's vibration as motion over UDP, in the layout of DiRT Rally 2.0.

1. In SimHub, on the rig's PC: choose DiRT Rally 2.0 and note the port. Its firewall must let that UDP port in.
2. In J3Sports: turn on Splinter Edition, enter the IP address of the rig's PC and the port, choose Gentle.
3. Press **Test rig** with nobody on the rig and the stop button in reach: it takes about a minute, 8 seconds for each direction. Press it again to stop.

   | Seconds | First | Then |
   |---|---|---|
   | 1-9 | speeding up | braking |
   | 10-18 | pushed to the right | pushed to the left |
   | 19-27 | turn right | turn left |
   | 28-36 | nose up | nose down |
   | 37-45 | lean right | lean left |
   | 46-54 | up | down |

4. Write down which ones move, and which go the wrong way. A wrong direction can be inverted in SimHub.

What the vibration was like is written to `data/j3shnipe/logs/splinter.csv`.

## Play with friends (NHL 27)

One player runs the game, up to three friends join over the Internet as Players 2 to 4, also for 2 against 2. Friends need only a controller: no copy of the game, and no strong PC. The picture comes from the host's PC.

1. **Host**: page **Online**, choose how many friends, press **Host a game** and send them the join code. Then press **Play**, and choose the sides in the game.
2. **Friend**: page **Online**, paste the code, press **Join**. If it does not connect within a few seconds, send the reply code to the host.
3. Use a cable instead of Wi-Fi: it matters most for quick controls.

- The host needs upload of the chosen number times the friends: 3 friends at 50 need about 150 Mbit/s.
- If a friend's line fails, leave the window open: it reconnects by itself for up to three minutes, as the same player.
- Pictures go to a friend's screen at once and can tear; F3 in their window stops that and costs a few milliseconds.
- Fastest answer: a cable instead of Wi-Fi, a screen of 120 Hz or more, and upload 30 instead of 50 for friends with about 100 Mbit/s.
- NVIDIA cards can join and host; neither is tested on a real one yet.
- Motion rig: with Splinter Edition switched on, a friend's rig also moves when they join somebody else's game.
- It needs `sudo pacman -S sdl3 ffmpeg opus libsodium` on Arch or CachyOS.
- Fair Play is on: everybody reacts about equally fast.

## If something is wrong

Close the game and send the whole folder `data/j3shnipe/logs`.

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
