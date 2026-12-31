# Heavenfall Beta: Play Monster Hunter 4 Ultimate on a Single Screen

**A fan-made mod for the European and American versions of Monster Hunter 4 Ultimate (3DS), designed for playing on a single screen in an emulator, and playable on a real 3DS too.**

Heavenfall Beta moves the menus of the bottom screen to the top screen, locks on to monsters without the touchscreen, scales down the HUD and adds Layered Gear, quality-of-life options and built-in cheats. Your game file is never modified.

> **Disclaimer:** Heavenfall Beta is an unofficial fan project, not affiliated with or endorsed by Capcom or Nintendo. It contains no game files: you need your own copy of the game, dumped from your own cartridge or console. It is provided as is, without any warranty (GPL v3). Back up your saves before installing; on a 3DS, custom firmware and homebrew are your own responsibility.

## Links

- **Downloads:** https://github.com/popzol/4u-heavenfall-mod-beta/releases/latest
- **Web installer:** https://popzol.github.io/4u-heavenfall-mod-beta/
- **Discord server**, for help, bug reports, feedback and news: https://discord.gg/qQwPRc8CDF

## Install it

| Where you play | How |
|---|---|
| **Windows** (Azahar or Citra) | [The Windows program](docs/install/windows.md) |
| **Linux or macOS** (Azahar or Citra) | [The program from a script](docs/install/linux.md), or the web installer |
| **Windows** (no emulator; European or American game) | [The PC port](docs/install/pc.md) |
| **Android** (no emulator; European or American game) | [The Heavenfall app](docs/install/android.md#the-heavenfall-app) |
| **Android** (Azahar) | [The web installer](docs/install/android.md#azahar-and-the-web-installer) |
| **Steam Deck** (Azahar) | [The web installer or the Linux script](docs/install/steam_deck.md) |
| **A real 3DS or New 3DS** (custom firmware) | [The Heavenfall Launcher app](docs/install/3ds.md) |

You need **your own decrypted copy of Monster Hunter 4 Ultimate** (European or American); on an emulator, Monster Hunter 4G can take its place (below). The Android app and the PC port also need the update:

| | European game | American game |
|---|---|---|
| **Android app and PC port** | with the **European** 1.1 update (some programs show it as 1.1.0) | with the **American** 1.1 update (some programs show it as 1.3.0) |
| **Emulator, web installer and 3DS** | the update is optional | the update is optional |

The game and its update must be of the same region. **If the European game never started in the Android app 1.2.0**, update the app to 1.3.0 or newer and let it build the game's code once more; your save stays.

With an emulator (Azahar or Citra, through the program or the web installer), **your own decrypted Monster Hunter 4G 1.2 (Rev 1)** (the Japanese game) works too: the installer asks its language, English with Klark231's translation, which the mod brings by itself (you do not install his patch: if it is installed in the emulator, the program takes it out and keeps a copy, and the web installer asks you to uninstall it), or Japanese. The Heavenfall app and the 3DS launcher take only Monster Hunter 4 Ultimate. **Your own decrypted copy of Monster Hunter XX** (Japanese) is optional: with it, Layered Gear also has XX's looks and the Jukebox XX's songs. You can dump your games from a cartridge or a 3DS with custom firmware ([how to dump your games](https://3ds.hacks.guide/dumping-titles-and-game-cartridges.html)).

> **Status:** Beta. It works with **Azahar** and **Citra** on PC, with the PC port (no emulator), with **Azahar** or the Heavenfall app on Android, and on a real 3DS through the launcher (without Single Screen Mode). It has not been tried on a real Steam Deck yet.

## What the mod adds

- **Single Screen Mode** (not on a 3DS): every menu of the bottom screen on the top screen.
  In Guild Card Awards, use the D-pad to select a category and press A to open it.
  When a medal shows the A prompt, press A to view its scroll and B to return to the medal.
  In chat, press Right from the second column, then Up or Down and A to choose a command.
- **Lock-on with L**, **Kick on Select**, **holding A** to keep gathering, **faster text**, a **faster camera** and a **closer or farther camera**.
- The START menu's third page opens **Hunters for Hire**, **Players** and **Hunter Search** without the touch screen; Hunters for Hire opens as a menu (the D-pad and A choose, B closes it), and in Hunter Search, X turns the search on or off.
- **Damage numbers** over monsters, in three styles (off unless you switch them on).
- **Better Camera** (a C-Stick camera and aim that follow the stick at once, its speed yours to set), **Start skips a monster's intro** when the game allows it, **new characters can skip the prologue** on the sand ship (off unless you switch it on), and a
  **Hunting Horn's songs** under the minimap.
- **HUD Layout** (Mod Settings, Interface, HUD, during a quest): move and resize the horn's song list and, on an emulator, the minimap, watching them change.
- An **item wheel**: hold L and push the C-Stick to use one of eight items (needs a C-Stick). It starts off: turn it on in Mod Settings, **Radial Menu**.
- A **weapon tree** at the Smithy: Forge Weapons shows each weapon class as a tree to forge and upgrade from.
- A **World-style sharpness gauge** that shrinks as each colour wears down.
- **Item marks**: a yellow star (white if you prefer) on upgraded items such as Mega Potions (two on level 3 ammo), and rare materials that glow on the quest rewards screen.
- A **Jukebox** at your Housekeeper and on the START menu's third page: one song or playlists of the game's music,
  played in the towns instead of their own, and the music of your fights, for all of them, a map or one monster;
  with Monster Hunter XX's game, XX's monster, area, town and hall themes too.
- **Your own songs** in the Jukebox, up to 128, from any audio or video file: added in the Windows program's *My
  songs* page, on the web installer or in the Android app (not on a 3DS).
- **A smaller HUD**, from 90% to 50%.
- **Layered Gear** at the Smithy: wear the look of any armor, weapon or Felyne gear over your own, with Monster Hunter XX's looks too, and the Wyporium's Rare Materials Exchange. Every item box puts on the looks you own, and its Sets line holds the game's Equipment Sets, Layered Sets and Combined Sets (an equipment set with a Layered Set, put on together). Your Guild Card shows your looks. Mod Settings can hide it for a character.
- **Edit Character** and **Edit Palico**, in Change Appearance at any item box: the character creation again, to change your hunter's name, gender, looks and voice, or your main Palico's, for free.
- You can read Japanese players’ names, chat and Guild Cards in every build. In MH4U, tap the keyboard’s book key and choose **日本語** to type kana. If the book is grey, turn suggestions on.
  - **かな** and **カナ** convert romaji. **ABC** types Latin letters. To leave Japanese, tap the book marked **JP** on the ABC tab and choose a language. Reopening starts on the ordinary keyboard.
  - Type a word in kana and press **変換** to choose kanji. Try **かり** for **狩り**. If a long phrase is missing, convert one word at a time.
  - With enough memory, the keyboard uses the dictionary of your Monster Hunter XX if you added it. Without that game, it offers common words, names, places and hunting phrases.
- **Display options**: 3D, glow and blur off, frame rate, field of view and more.
- **Cheats**, off unless you tick **Enable cheats** when installing (on a 3DS: the launcher's More > Cheats): damage multipliers (dealt and taken), faster gathering, Capture Guru and Autotracker always on, quicker flex, sharpening and quest end, and more. Never play in multiplayer with cheats without telling the other hunters.

**Your save stays in the original game.** You can [play without Heavenfall](docs/back_to_mh4u.md) and come back later. Keep the extra files beside your save, including your Layered Gear, settings and Jukebox.

Change most options during play on the third page of the START menu under **Mod Settings**. In **Interface → Menus**, each hunter can turn **Quest Stars** on or off. The emulator installers also let you leave quest stars out under **Options → Other / QoL**.

The full list is in **[what the mod adds](docs/features.md)**, and every change in the **[changelog](CHANGELOG.md)**.

## Help

- **[Questions and problems](docs/faq.md)**: antivirus warnings, HD texture packs, other mods, cheats and how to report a bug.
- **Updating or removing the mod:** see your platform's page above.

## For developers

- [How it works](docs/how_it_works.md): what the mod changes in the game and how the installation is built.
- [Editing the interface](docs/editing_the_ui.md): capture the game's screens, reposition their elements and test your changes.
- [Development](docs/develop/development.md): running the program from source, building it and publishing a release.

## Credits and license

- **Developed by:** popzol and BlitzWOLF.
- **Cheats:** the field-of-view (FOV) code is by mikewii7, and the online fix is by Klark231. The visual and frame-rate cheats come from the Monster Hunter 4 Ultimate community.
- **English translation of Monster Hunter 4G:** by Klark231, from his "MH4G English Patch" (v7)
- **Game data reference:** [Kiranico](https://mh4u.kiranico.com/).
- **Damage numbers:** their features and options follow PurplefinNeptuna's Monster Hunter Generations Ultimate mod "Damage Numbers"; the digits are drawn from Open Sans (SIL Open Font License 1.1).
- **World-style sharpness gauge:** by Jamo (JamoMH), from the mod "MH4U MH4G World Style Sharpness Indicator"
- **Fixed Advanced Quests cheat:** by Jamo (JamoMH), from his code "Quest Rotation Stabilizer / Advanced Quest Stabilizer"
- **Anti Flinch** by Jamo (JamoMH), adapted from his EUR and USA codes.
- **Skip Smithy Forging Animation:** by Zarios, from his codes "Skip Smithy forging animation" and "Restore Smithy forging animation"
- **Eat and Drink Faster cheat:** the skill it answers for and the speeds were found by khorne-hub in the Android app 4u-native
- **Long Sword Spirit Gauge (P3rd) cheat:** by QQ 207565704, ZiRan_ice and Caza_MH, from their codes "Long Sword Spirit Gauge MHP3rd Mod" (MH4U USA 1.1)
- **Scene Skip:** the structures of the game's scenes come from khorne-hub's 4u-native.
- **Caravan quests in the Gathering Hall:** the idea and the game's structures come from khorne-hub's 4u-native.
- **Linux start script:** based on the one hndll56 contributed.

**License:** [GNU General Public License v3.0 or later](LICENSE). Monster Hunter is a trademark of Capcom. This is an unofficial fan project, not affiliated with or endorsed by Capcom.
