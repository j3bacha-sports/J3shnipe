J3SPORTS: UPDATING
==================
For you if you already have J3Sports or the beta (J3sportsbeta) on this PC.
There is no beta anymore: this one folder has everything.


IMPORTANT

- Do NOT unpack this over your old folder.
- Do NOT delete the old folder yet. Your saves are in it.


UPDATE

1. Close the game and the old launcher.
2. If your old folder is called J3Sports, rename it to J3Sports-old.
   A folder called J3sportsbeta can keep its name.
3. Download the whole new J3Sports folder and put it right beside the old one,
   in the same place.
4. Open a terminal in the NEW folder and paste this line. Google Drive removes
   the permission to run programs, and this gives it back:

   chmod +x J3Sports.sh j3shnipe_emu tools/keepawake tools/j3link games/mlb26/kyty_emulator games/mlb26/tools/keepawake games/ufc6/j3shnipe_emu

5. Played MLB or UFC with the old folder? Copy those saves by hand now, before
   you start these games in the new folder. Copy the folder "data":
     MLB   from old  games/mlb26/data   to new  games/mlb26/
     UFC   from old  games/ufc6/data    to new  games/ufc6/
6. Open J3Sports.sh in the new folder. Choose your game folder again and set
   your graphics and controls again: settings do not move over.
7. Start NHL 27 once. The new folder takes over your NHL saves and the shaders
   you already built, by itself.
8. Look in each game whether your saves are there.
9. All there? Now you can delete the old folder, and the beta.


NHL SAVES MISSING?

Do not delete anything. Close the game. Copy the folder _SaveData
   from old  data/j3shnipe/run/
   to new    data/j3shnipe/run/
and let it replace the one there.


GOOD TO KNOW

- Had both the old main version and the beta? The newest NHL saves are taken.
- Playing online with friends: everybody needs this same new version.
- Something wrong? Close the game and send data/j3shnipe/logs/game.log
