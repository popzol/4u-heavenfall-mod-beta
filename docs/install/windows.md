# Installing on Windows

[Back to the README](../../README.md)

## What you need

1. Windows.
2. The **Azahar** emulator ([azahar-emu.org](https://azahar-emu.org/)) or Citra.
3. Your own decrypted copy of Monster Hunter 4 Ultimate (European or American), or Monster Hunter 4G 1.2 (Rev 1) (Japanese), played in English with Klark231's translation, which the mod brings by itself, or in Japanese: a `.3ds`, `.cia`, `.zcci` or `.zcia` file. The installer only needs the base game for an emulator.
4. Optional: your own decrypted copy of Monster Hunter XX (Japanese), for its Layered Gear looks.

## Steps

1. **Download the program.** Download `HeavenfallBeta-Installer-windows.zip` from the [latest release](https://github.com/popzol/4u-heavenfall-mod-beta/releases/latest) and extract it anywhere (for example, on your Desktop).
2. **Open it.** Double-click `HeavenfallBeta.exe`. The program is not digitally signed, so Windows may show "Windows protected your PC": if you downloaded it from the official repository, click **More info**, then **Run anyway**. It picks English or Spanish from your system language; you can change it at the bottom of the left panel.
3. **Select your game file.** The **Install** page looks for your game in your emulator's game folders, Downloads, Desktop and Documents. If it can't find it, click **Choose…**. With Monster Hunter 4G, the **Game language** row below it picks English (Klark231's translation) or Japanese. Step 2 offers Japanese Monster Hunter XX. Click **Add** for a copy the installer found or **Choose…** to browse. **Remove** takes an optional file out again.
4. **Check the destination.** The program finds your Azahar or Citra. If it can't, click **Choose folder…** and select your emulator's folder (in Azahar, **File > Open Azahar Folder > User Folder** opens it).
5. **Choose your options.** Each tab has its own switch. **Single screen** includes HUD size and aspect ratio. **Layered gear** includes the Rare Materials Exchange. **Cheats** enables the in-game Cheats group. **Other / QoL** includes the controls, co-op features and Jukebox. It can also include quest stars. Each hunter can toggle them in **START → Mod Settings → Interface → Menus**.
6. **Click Install.** If the emulator was running the game, restart emulation. If the button is disabled, the message below it says what's missing.
7. **Play on a single screen.** In Azahar, choose the **Single Screen** layout (View > Screen Layout).

> **Tip:** keep a backup of your save before installing a new mod, just in case.

## Updating, changing options or removing the mod

- **To update:** close the program and open `HeavenfallBeta-update.exe`, in the same folder. It updates the program and rebuilds older installs with your options. It leaves a newer mod alone. Then restart emulation. If your folder doesn't have that file, download the latest release again.
- If an install stops, run it again. The installer recovers songs you added by hand. If a new mod file replaces a file of your own, the backup is in a folder with `.replaced-` in its name beside the mod folder.
- **To change your options:** change them on the Options page and click **Update** on the Install page (or **Apply now** on the Options page).
- **To play MH4U without the mod for a while:** click **Remove Heavenfall Beta for now** on the Install page: it keeps your Heavenfall Beta data in a folder, and installing the mod again brings it back ([details](../back_to_mh4u.md)).
- **To uninstall:** click **Uninstall** on the Install page. The program only removes the files it installed. Materials from Monster Hunter XX and Foreign Scrap then show as unknown items in your save: do not sell or discard them; they come back when you install the mod again.

Problems? See [questions and problems](../faq.md).
