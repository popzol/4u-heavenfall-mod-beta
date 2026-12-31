"""Small per-user GUI memory (last paths and settings), stored in the home folder."""

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

from core.app.edition import edition, migrate_legacy_user_folder

PREFERENCES_PATH = edition().home / "gui.json"


@dataclass
class Preferences:
    rom_path: str = ""
    xx_rom_path: str = ""      # MH XX's ROM, asked for only while the options need it (Settings.needs_xx)
    other_rom_path: str = ""
    other_left_out: bool = False  # keep the updater from searching after Remove
    xx_left_out: bool = False  # the player took it out where it is optional: not looked for until he chooses one
    mh4g_language: str = ""    # MH4G's language (Settings.mh4g_language); "" follows the computer's language
    output_dir: str = str(Path.cwd() / "output")
    last_settings: dict = field(default_factory=dict)
    language: str = ""         # "" until the player picks one: the window follows the system language (gui/qt/app.py)
    appearance: str = "dark"   # system | light | dark
    platform: str = "emulator"  # emulator | console (a real 3DS) | pc_port (the edition's PC port)
    mode: str = "randomize"     # randomize | fix (a game in progress, core/app/fix.py)
    install_options: dict = field(default_factory=dict)  # the Install page's choices
    debug_options: dict = field(default_factory=dict)  # the Debug tab's choices (main edition only; all off at first)
    install_target: str = "auto"  # "auto" or the mod folder to install into
    sd_root: str = ""           # the 3DS SD card's root (Luma3DS form)
    randomizer_settings: dict = field(default_factory=dict)  # the Randomizer page's settings
    pc_port_folder: str = ""    # the PC port target: the folder the port's zip was unpacked to
    pc_port_game: str = ""      # its game file, European or American ("" until found or chosen)
    pc_port_mh4g: str | None = None  # follow the selected pair until the port gets its own choice
    pc_port_update: str = ""    # its 1.1 update file (the same region's)
    pc_port_region: str = ""    # the region the player chose when both games are found ("eur", "usa"; "": not chosen)
    pc_port_hd: bool = True     # link or copy the emulator's HD pack for the game's region (else the other's), if any
    pc_port_files: str = "link"  # the game and the update in the port: "link" (where the disk allows) or "copy"
    # (no pc_port_save: Copy my save is asked again each time, never remembered: gui/qt/state.py)

    def __post_init__(self) -> None:
        self._path = PREFERENCES_PATH   # its file from now on: a search that ends late saves there (B985)

    @classmethod
    def load(cls) -> "Preferences":
        if PREFERENCES_PATH.parent == edition().home:       # a tool reads the choices without starting the app
            migrate_legacy_user_folder()
        try:
            values = json.loads(PREFERENCES_PATH.read_text(encoding="utf-8"))
            prefs = cls()
            if not isinstance(values, dict):
                return prefs
            for key in cls.__dataclass_fields__:
                default = getattr(prefs, key)
                value = values.get(key)
                if isinstance(value, str if default is None else type(default)):
                    setattr(prefs, key, value)
            # Older versions kept a path even after the player turned the option off.
            enabled = prefs.install_options.pop("exclusives", None)
            if enabled is False or values.get("exclusives_disabled") or prefs.other_left_out:
                prefs.other_rom_path = ""
            return prefs
        except (OSError, ValueError, TypeError):
            return cls()

    def save(self) -> None:
        try:
            self._path.parent.mkdir(parents=True, exist_ok=True)
            self._path.write_text(json.dumps(asdict(self), indent=2), encoding="utf-8")
        except OSError:
            pass  # preferences are a convenience; never fail because of them
