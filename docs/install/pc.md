# Installing the PC port

[Back to the README](../../README.md)

The PC port plays Heavenfall Beta on Windows (and Linux through Proton) with no emulator: the game runs on your computer itself. The Heavenfall Beta Installer sets it up. For an emulator, see [the Windows program](windows.md) instead.

## What you need

1. Your own decrypted copy of the **European or American** Monster Hunter 4 Ultimate (a `.3ds`, `.cci` or `.cxi` file) and of its **1.1 update** (a `.cia` file, or the update installed in the emulator), both of the same region. It is the game's only update; some programs show it as version 1.1.0 (European) or 1.3.0 (American). The port always plays Monster Hunter 4 Ultimate.
2. Optionally, your own decrypted copy of Monster Hunter XX (Japanese): Layered Gear then has its looks too.
3. An internet connection to download the [latest PC port](https://github.com/popzol/Heavenfall-Ports-recomp/releases/latest).
4. Free space for the port and the code it makes at its first start, and for a copy of the game next to it, unless the port is on the same disk as your game files and you choose **Link** (the game then uses almost none).

## Installing

Open the [Heavenfall Beta Installer](windows.md) and choose **PC port**. On **Install**, follow these steps.

1. Choose MH4U and its 1.1 update. If the installer finds both pairs, **Game version** lets you switch regions. It starts with the region of your last emulator save and remembers your choice.
2. Add Japanese Monster Hunter XX if you want its looks in Layered Gear.
3. Choose a new or empty folder, or the folder containing `MH4UHeavenfallPC.exe`. Choose **Link** to save space on the same disk or **Copy** for separate game and update files.
4. Choose whether to use your emulator's HD pack and save.

Check **Options** for Single Screen Mode, HUD size and other settings. Press **Install**. The installer downloads the port if needed, sets up the game and makes the mod. Then start `MH4UHeavenfallPC.exe`.

## The HD pack and your save

- If you have an HD texture pack, the installer links it into the port (or copies it when it is on another disk) together with Heavenfall's own HD pictures, which the port itself keeps up to date each time it updates the mod. A pack for the game you chose comes first; without one, the other region's pack is used, and the installer says which one it takes.
- The installer can bring an emulator's save into the port. It lists every save with hunters your emulators have, of the American or the European game (the port takes either into the game it plays), the last played first, and you choose which one. It only reads the emulator's save and never changes it. The port itself also has Import, Export and Undo the import.
- The switch to copy your save is off every time the installer opens. If the port already has a save, the installer asks before replacing it (the port keeps the old one in its save_backups folder first). Close the port before installing: the installer will not change it while it runs.

## Updating

The port updates itself and the mod when it starts. Press **Update** in the installer after adding or removing a game or changing options.

## Good to know

- When changing regions, leave room for both copies until the new game is ready. If another program has a file open, close it and try again.
- If the port cannot set up the new game, the installer restores your previous files and options. If it cannot put a file back, the message tells you where to find the backup.
- The game files in the port's folder are your own copy: keep them to yourself and never share them.
- The port keeps its saves apart from the emulator's.
