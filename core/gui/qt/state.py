"""What the pages share: the game files, where the mod goes, the player's own options, the platform and whether a
task is running. One AppState per window; pages read it and listen to `changed(key)`, and only the page that owns a
value writes it (Install: the files and the target; Options: `personal`; the window: `console`).

It is kept in the preferences file (gui/preferences.py) on every change.
"""

from __future__ import annotations

from PySide6.QtCore import QObject, Signal

from core.gui.preferences import Preferences


def default_mh4g_language(locale=None) -> str:
    """MH4G's language when the player has not chosen one: Japanese on a computer in Japanese, English otherwise.
    `locale`: Qt's, default the system's."""
    from PySide6.QtCore import QLocale
    locale = locale if locale is not None else QLocale.system()
    return "jpn" if locale.language() == QLocale.Language.Japanese else "eng"


class AppState(QObject):
    changed = Signal(str)   # the key that changed: rom_path, xx_rom_path, target, sd_root, personal,
    #                         console, busy

    def __init__(self, preferences: Preferences | None = None):
        super().__init__()
        self.preferences = preferences if preferences is not None else Preferences.load()
        self._busy = False
        self._pc_port_save = False

    # -- the game files (Install page)
    @property
    def rom_path(self) -> str:
        return self.preferences.rom_path

    @rom_path.setter
    def rom_path(self, value: str) -> None:
        self._set("rom_path", value)

    @property
    def xx_rom_path(self) -> str:
        """MH XX's ROM: the Install page asks for it, and the runs need it, while the player's choices add a ported
        monster or the models pack (`needs_xx`)."""
        return self.preferences.xx_rom_path

    @xx_rom_path.setter
    def xx_rom_path(self, value: str) -> None:
        if value:
            self.preferences.xx_left_out = False
        self._set("xx_rom_path", value)

    def leave_xx_out(self) -> None:
        """The player takes MH XX's file out: no run reads it, and it is not looked for until he chooses one again."""
        self.preferences.xx_left_out = True
        self._set("xx_rom_path", "")

    @property
    def xx_left_out(self) -> bool:
        """MH XX's file is out by the player's choice, which counts only while his options do not need it."""
        return self.preferences.xx_left_out and not self.needs_xx

    @property
    def needs_xx(self) -> bool:
        """The player's own options (Options page) add a ported monster or the models pack: Settings.needs_xx."""
        from core.app.presets import install_settings
        return install_settings(self.personal).for_base(mh4g=not self.pc_port and self.is_mh4g).needs_xx

    @property
    def offers_xx(self) -> bool:
        """Maps, looks, songs or the Japanese dictionary can use the optional game."""
        from core.app.edition import edition
        from core.app.presets import install_settings
        chosen = install_settings(self.personal)
        keyboard = (self.pc_port or not self.is_mh4g) and not self.other_rom_path
        return edition().new_maps or (edition().xx_optional and (
            keyboard or chosen.layered_equipment or (chosen.jukebox and getattr(chosen, "jukebox_xx", False))))

    @property
    def other_rom_path(self) -> str:
        from core.app.edition import edition
        if not edition().both_games:    # a path saved by a program that offered it stays in the preferences
            return ""
        prefs = self.preferences
        if self.pc_port:
            if prefs.pc_port_mh4g is not None:
                return prefs.pc_port_mh4g
            if prefs.other_rom_path and self.is_mh4g:
                return prefs.rom_path
        return prefs.other_rom_path

    @other_rom_path.setter
    def other_rom_path(self, value: str) -> None:
        if self.pc_port:
            self._set("pc_port_mh4g", value, key="other_rom_path")
        else:
            self.preferences.other_left_out = not value
            self._set("other_rom_path", value)

    def leave_other_out(self) -> None:
        self.other_rom_path = ""

    def other_rom_for(self, settings):
        from pathlib import Path
        if getattr(settings, "exclusives", False) and self.other_rom_path:
            return Path(self.other_rom_path)
        return None

    @property
    def is_mh4g(self) -> bool:
        """The chosen game is Monster Hunter 4G, MH4U's Japanese release: the Install page offers its language."""
        from core.game.executable import titles
        kind = titles.file_kind(self.rom_path) if self.rom_path else None
        return kind == (titles.MH4U, titles.JPN)

    @property
    def mh4g_language(self) -> str:
        """MH4G's language for a run (Settings.mh4g_language): the player's choice, else the computer's language's
        default (`default_mh4g_language`)."""
        from core.app.settings import MH4G_LANGUAGES
        chosen = self.preferences.mh4g_language
        return chosen if chosen in MH4G_LANGUAGES else default_mh4g_language()

    @mh4g_language.setter
    def mh4g_language(self, value: str) -> None:
        self._set("mh4g_language", value)

    def run_settings(self, settings):
        """`settings` with what the Install page chooses beside the base game (its language and the other game)."""
        settings.mh4g_language = self.mh4g_language
        settings.exclusives = bool(self.other_rom_path)
        return settings

    def xx_rom_for(self, settings) -> str:
        """The MH XX file a run reads: the chosen one when the settings need it (`needs_xx`) or the edition offers it
        (`offers_xx`), else none."""
        if not self.xx_rom_path or self.offers_xx:
            return self.xx_rom_path
        if settings is None:  # Looking up the destination without a build request.
            return ""
        return self.xx_rom_path if settings.for_base(mh4g=not self.pc_port and self.is_mh4g).needs_xx else ""

    # -- where the mod goes (Install page): "auto" (the emulator found) or a mod folder; the 3DS SD card's root
    @property
    def target(self) -> str:
        return self.preferences.install_target

    @target.setter
    def target(self, value: str) -> None:
        self._set("install_target", value, key="target")

    @property
    def sd_root(self) -> str:
        return self.preferences.sd_root

    @sd_root.setter
    def sd_root(self, value: str) -> None:
        self._set("sd_root", value)

    # -- the player's own options (Options page): field -> value as saved in a settings file (enums by value)
    @property
    def personal(self) -> dict:
        """The saved choices over the defaults (gui_defaults.json), so a first start needs no visit to Options; a saved
        choice for an option the presets no longer offer is dropped."""
        from core.app.presets import personal_defaults
        defaults = personal_defaults()
        return {**defaults, **{k: v for k, v in self.preferences.install_options.items() if k in defaults}}

    @personal.setter
    def personal(self, values: dict) -> None:
        self._set("install_options", dict(values), key="personal")

    # -- the main installer's Debug tab (core/app/debug_options.py): field -> bool, every one off until ticked; empty in
    # an edition without the tab. Kept apart from `personal`: no preset and no installer option holds it
    @property
    def debug(self) -> dict:
        from core.app.edition import edition
        if "debug" not in edition().pages:
            return {}
        from core.app.debug_options import defaults
        base = defaults()
        return {**base, **{k: bool(v) for k, v in self.preferences.debug_options.items() if k in base}}

    @debug.setter
    def debug(self, values: dict) -> None:
        self._set("debug_options", dict(values), key="debug")

    # -- the platform (the window's selector)
    @property
    def console(self) -> bool:
        return self.preferences.platform == "console"

    @console.setter
    def console(self, value: bool) -> None:
        self.platform = "console" if value else "emulator"

    @property
    def platform(self) -> str:
        """"emulator", "console" or "pc_port" (the window's selector; `Edition.platforms` says which an edition has)."""
        return self.preferences.platform

    @platform.setter
    def platform(self, value: str) -> None:
        self._set("platform", value, key="console")     # (the key the pages already listen to)

    @property
    def pc_port(self) -> bool:
        return self.preferences.platform == "pc_port"

    # -- the PC port target (Install page; core/install/pc_port.py)
    @property
    def pc_port_folder(self) -> str:
        return self.preferences.pc_port_folder

    @pc_port_folder.setter
    def pc_port_folder(self, value: str) -> None:
        self._set("pc_port_folder", value, key="pc_port")

    @property
    def pc_port_game(self) -> str:
        return self.preferences.pc_port_game

    @pc_port_game.setter
    def pc_port_game(self, value: str) -> None:
        self._set("pc_port_game", value, key="pc_port")

    @property
    def pc_port_update(self) -> str:
        return self.preferences.pc_port_update

    @pc_port_update.setter
    def pc_port_update(self, value: str) -> None:
        self._set("pc_port_update", value, key="pc_port")

    @property
    def pc_port_region(self) -> str:
        """The region of the game the player chose in the list of the PC port ("eur" or "usa"); "" while they have
        not chosen (the page then follows the save played last)."""
        return self.preferences.pc_port_region

    @pc_port_region.setter
    def pc_port_region(self, value: str) -> None:
        self._set("pc_port_region", value, key="pc_port")

    @property
    def pc_port_hd(self) -> bool:
        return self.preferences.pc_port_hd

    @pc_port_hd.setter
    def pc_port_hd(self, value: bool) -> None:
        self._set("pc_port_hd", bool(value), key="pc_port")

    @property
    def pc_port_files(self) -> str:
        """How the game and the update go into the port: "link" (hard links where the disk allows) or "copy"
        (install/pc_port.py LINK, COPY)."""
        return self.preferences.pc_port_files

    @pc_port_files.setter
    def pc_port_files(self, value: str) -> None:
        self._set("pc_port_files", value, key="pc_port")

    @property
    def pc_port_save(self) -> bool:
        """Copy my save into the port: off each time the window opens (kept in memory only, never in the preferences: a
        later Update to change an option must not put the emulator's save over the port's progress)."""
        return self._pc_port_save

    @pc_port_save.setter
    def pc_port_save(self, value: bool) -> None:
        if self._pc_port_save != bool(value):
            self._pc_port_save = bool(value)
            self.changed.emit("pc_port")

    # -- one task at a time (build, install, randomize, fix): pages disable their run buttons while busy
    @property
    def busy(self) -> bool:
        return self._busy

    def claim(self) -> bool:
        """Mark a task as running; False when another one already is."""
        if self._busy:
            return False
        self._busy = True
        self.changed.emit("busy")
        return True

    def release(self) -> None:
        if self._busy:
            self._busy = False
            self.changed.emit("busy")

    def _set(self, attribute: str, value, key: str | None = None) -> None:
        if getattr(self.preferences, attribute) == value:
            return
        setattr(self.preferences, attribute, value)
        self.preferences.save()
        self.changed.emit(key or attribute)
