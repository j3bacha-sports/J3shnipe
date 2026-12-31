J3SPORTS: STARTING FRESH
========================
For you if you never had J3Sports on this PC.
Had it before, or the beta? Read "README - UPDATING.txt" instead.


WHAT YOU NEED

- A 64-bit Linux, fully up to date.
- An AMD Radeon card with current Mesa drivers. NVIDIA cards (driver 580 or
  newer) are supported too, but have not been tested on a real one yet.
- Your own copy of the game. No game is included here.
    NHL 27            PPSA34063, version 01.003.001
    MLB The Show 26   PPSA30630, version 01.018.000
    EA Sports UFC 6   PPSA23566, version 01.005.000
- Python with GTK 4. On Arch or CachyOS:
    sudo pacman -S python-gobject gtk4


INSTALL

1. Download the whole J3Sports folder and unpack it where you have space.
   Keep all files together.
2. Open a terminal in that folder and paste this line. Google Drive removes
   the permission to run programs, and this gives it back:

   chmod +x J3Sports.sh j3shnipe_emu tools/keepawake tools/j3link games/mlb26/kyty_emulator games/mlb26/tools/keepawake games/ufc6/j3shnipe_emu

3. Open J3Sports.sh.
4. Pick a game on the left, press Choose folder, and choose your game folder:
   the one with eboot.bin in it.
5. Press Play.

The first start and the first match stutter while the game's shaders are
built. That gets better by itself.


NVIDIA CARDS

- Not tested on a real NVIDIA card yet. A log from your first match helps.
- The launcher sees the card and starts with safe settings: FSR 2, 60 fps, no
  HDR. Play one match like that, then change one thing at a time.
- DLSS is NOT in this download: it needs files from NVIDIA that we do not
  include. Use FSR 2 or FSR 3. FSR 3 also has frame generation.
- The launcher hides what your card cannot do, such as NVIDIA Smooth Motion on
  RTX 20 and 30.
- MLB and UFC 6 start with lighter settings on NVIDIA too, but are less ready
  for it than NHL 27. Start with NHL 27.
- What each card can do: see "NVIDIA cards" in README.md.


GOOD TO KNOW

- The first time, each game starts with lighter graphics unless you have a
  Radeon RX 9000 with 16 GB. Change one thing at a time on the Graphics page.
- Opened MLB or UFC here before and it runs badly? Your saved settings stay as
  they were. Turn these off on the Graphics page:
    MLB   Maximum graphics, FSR frame generation, Neural rendering, HDR,
          Ray traced player shadows. Set Frame rate to 60.
          NVIDIA: also AMD FSR 4.
    UFC   Ray traced lighting, Detailed hair for everybody.
- Card with 12 GB or less: close browsers and video programs before you play.
- Playing online with friends needs this too, on Arch or CachyOS:
    sudo pacman -S sdl3 ffmpeg opus libsodium
  Everybody needs this same version. More in README.md.
- Something wrong? Close the game and send the newest log:
    NHL   data/j3shnipe/logs/game.log
    MLB   games/mlb26/data/kytyps5/logs/game.log
    UFC   games/ufc6/data/j3shnipe/logs/game.log
