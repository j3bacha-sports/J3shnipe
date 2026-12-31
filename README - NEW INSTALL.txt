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


GOOD TO KNOW

- The launcher picks careful graphics settings for your card. Change one thing
  at a time on the Graphics page.
- Card with 12 GB or less: close browsers and video programs before you play.
- Playing online with friends needs this too, on Arch or CachyOS:
    sudo pacman -S sdl3 ffmpeg opus libsodium
  Everybody needs this same version. More in README.md.
- Something wrong? Close the game and send the newest log:
    NHL   data/j3shnipe/logs/game.log
    MLB   games/mlb26/data/kytyps5/logs/game.log
    UFC   games/ufc6/data/j3shnipe/logs/game.log
