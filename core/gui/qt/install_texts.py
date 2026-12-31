"""Bilingual UI strings for the Install page (split from `install_page.py`)."""

from __future__ import annotations

from core.app.edition import edition
from core.install import find_games
from core.gui.i18n import T

TITLE = T("Instalar", "Install")

# ---- texts ----------------------------------------------------------------------------------------------------------

# The page's steps: a short line under each title, the rest in its tooltip
T_FILES = T("Juego base", "Base game")
T_PC_GAME_STEP = T("Juego y actualización", "Game and update")
T_FILES_HELP = T("Elige MH4U europeo o americano, o MH4G 1.2 (Rev 1), descifrado.",
                 "Choose decrypted MH4U (Europe or USA) or MH4G 1.2 (Rev 1).")
T_FILES_MORE = T("Vale el .3ds, el .cia o los comprimidos de Azahar. El juego no se modifica, y el mod se instala para "
                 "su región.",
                 "A .3ds, a .cia or Azahar's compressed files will do. The game is never changed, and the mod is "
                 "installed for its region.")
T_MH4G = T("Monster Hunter 4G 1.2 (Rev 1)", "Monster Hunter 4G 1.2 (Rev 1)")
T_OTHER_ADD = T("Añadir", "Add")
T_OTHER_FOUND = T("Encontrado, sin añadir.", "Found, not added.")
T_OTHER_HELP = (T("Opcional. Añade aspectos de equipo superpuesto, objetos y misiones de evento.",
                  "Optional. Adds Layered Gear looks, items and event quests.") if edition().own_save else
                T("Añade aspectos, objetos y eventos. Para conseguir el equipo, activa Equipo exclusivo en Trucos.",
                  "Adds looks, items and event quests. Turn on Exclusive Gear under Cheats to get the equipment."))
T_OTHER_REMOVE_MORE = T("Desactiva los exclusivos. Lo que hayas forjado sigue en tu partida, sin poder usarse hasta "
                        "que vuelvas a añadir el otro juego.",
                        "Turns the exclusives off. What you have forged stays in your save, unusable until you add the "
                        "other game again.")
T_OTHER_MH4U = T("Monster Hunter 4 Ultimate (Europa o América)", "Monster Hunter 4 Ultimate (Europe or USA)")
T_OTHER_FIRST = {
    "mh4u": T("Para los exclusivos, elige MH4U (Europa o América) en Instalar.",
              "For the exclusives, choose MH4U (Europe or USA) on the Install page."),
    "mh4g": T("Para los exclusivos, elige Monster Hunter 4G 1.2 (Rev 1) en Instalar.",
              "For the exclusives, choose Monster Hunter 4G 1.2 (Rev 1) on the Install page."),
}
T_OTHER_BAD = T("Cambia o quita el archivo del paso 3.", "Replace or remove the file in step 3.")
T_MH4G_LANGUAGE = T("Idioma del juego", "Game language")
T_MH4G_LANGUAGE_HELP = T("Monster Hunter 4G está en japonés. En inglés lleva la traducción de Klark231.",
                         "Monster Hunter 4G is in Japanese. In English it carries Klark231's translation.")
MH4G_LANGUAGES = {"eng": T("Inglés (traducción de Klark231)", "English (Klark231's translation)"),
                  "jpn": T("Japonés (日本語)", "Japanese (日本語)")}
T_XX_HELP = T("Hace falta con monstruos de otros juegos o con los modelos extra (página Opciones).",
              "Needed with the extra monsters or the extra models (Options page).")
T_XX_HELP_MORE = T("La versión japonesa de Monster Hunter XX, ya descifrada.",
                   "The Japanese version of Monster Hunter XX, already decrypted.")
T_XX_OPTIONAL = T("Opcional. Añade aspectos al equipo superpuesto y su diccionario japonés a MH4U.",
                  "Optional. Adds Layered Gear looks and its Japanese dictionary to MH4U.")
T_XX_OPTIONAL_MORE = T("Con él, el Wyporio canjea también los materiales raros nuevos que esos aspectos piden. Sin él, "
                       "solo los de Monster Hunter 4 Ultimate. La versión japonesa, ya descifrada.",
                       "With it, the Wyporium also trades the new rare materials those looks ask for. Without it, only "
                       "Monster Hunter 4 Ultimate's. The Japanese version, already decrypted.")
T_MH4U = T("Monster Hunter 4 Ultimate", "Monster Hunter 4 Ultimate")
T_MHXX = T("Monster Hunter XX (japonés)", "Monster Hunter XX (Japanese)")
T_CHOOSE = T("Elegir…", "Choose…")
T_NOT_CHOSEN = T("Sin elegir", "Not chosen")
T_XX_REMOVE = T("Quitar", "Remove")
T_XX_REMOVE_MORE = T("El mod se hará sin Monster Hunter XX. Los aspectos suyos que lleves puestos se quitan al cargar "
                     "la partida; lo comprado se conserva y vuelve si lo eliges otra vez.",
                     "The mod will be made without Monster Hunter XX. Its looks you are wearing come off when the "
                     "hunter loads; what you bought is kept and comes back if you choose it again.")
T_CHECKING = T("Comprobando…", "Checking…")
T_OK = T("✓ Correcto", "✓ Valid")
T_BAD = T("✗ {problem}", "✗ {problem}")
T_OK_REGION = T("✓ Correcto · {region}", "✓ Valid · {region}")

# Where a game file was found (find_games.Candidate.source) and the other files found
T_SEARCHING = T("Buscando tus juegos…", "Looking for your games…")
T_FOUND = {
    find_games.EMULATOR_FOLDER: T("Encontrado en la lista de juegos de {place}.", "Found in {place}'s game list."),
    find_games.EMULATOR_INSTALLED: T("Encontrado entre los juegos instalados de {place}.",
                                     "Found among the games installed in {place}."),
    find_games.USER_FOLDER: T("Encontrado en tu carpeta {place}.", "Found in your {place} folder."),
}
T_OTHERS = T("Otros archivos encontrados", "Other files found")

# Why Install is disabled (one sentence per cause, shown beside the button)
T_WHY_NO_MH4U = T("Elige Monster Hunter 4 Ultimate o Monster Hunter 4G 1.2 (Rev 1).",
                  "Choose Monster Hunter 4 Ultimate or Monster Hunter 4G 1.2 (Rev 1).")
T_WHY_BAD_MH4U = T("El juego base no sirve (mira el motivo arriba).",
                   "The base game cannot be used (see the reason above).")
T_WHY_NO_MHXX = T("Falta el archivo de Monster Hunter XX (tus opciones lo necesitan).",
                  "The Monster Hunter XX file is missing (your options need it).")
T_WHY_BAD_MHXX = T("El archivo de Monster Hunter XX no sirve (mira el motivo arriba).",
                   "The Monster Hunter XX file cannot be used (see the reason above).")
T_WHY_CHECKING = T("Comprobando los archivos del juego…", "Checking the game files…")
T_WHY_NO_EMU = T("No hay un emulador donde instalar: elige su carpeta.",
                 "There is no emulator to install into: choose its folder.")
T_WHY_NO_SD = T("Elige primero la tarjeta SD de la 3DS.", "Choose the 3DS SD card first.")

T_DEST = T("Destino", "Destination")
T_EMU_FOLDER = T("Elegir carpeta…", "Choose folder…")
T_NO_EMU = T("No se encontró ningún emulador (Azahar, Citra, Lime3DS). Elige su carpeta.",
             "No emulator found (Azahar, Citra, Lime3DS). Choose its folder.")
T_SD = T("Tarjeta SD de la 3DS", "3DS SD card")
T_SD_PLACEHOLDER = T("— elige una tarjeta —", "— choose a card —")
T_SD_HELP = T("Se copia a la carpeta luma de la tarjeta (Luma3DS).", "Copied to the card's luma folder (Luma3DS).")
T_FTP = T("Exportar para FTP…", "Export for FTP…")
T_FTP_TITLE = T("Sin sacar la tarjeta (FTP)", "Without removing the card (FTP)")
T_FTP_HELP = T(
    "1. Exporta y copia mh4u_luma.pack a la raíz de la tarjeta.\n"
    "2. Copia 3ds/mh4u_installer.3dsx a la carpeta /3ds/.\n"
    "3. Ejecuta el instalador desde el Homebrew Launcher.\n"
    "En Luma activa «Enable game patching» (mantén SELECT al encender).",
    "1. Export, then copy mh4u_luma.pack to the card's root.\n"
    "2. Copy 3ds/mh4u_installer.3dsx to the /3ds/ folder.\n"
    "3. Run the installer from the Homebrew Launcher.\n"
    "In Luma enable \"Enable game patching\" (hold SELECT when powering on).")

T_INSTALL = T("Instalar", "Install")
T_UPDATE = T("Actualizar", "Update")
T_UNINSTALL = T("Desinstalar", "Uninstall")
T_LOG = T("Registro", "Log")

T_ASK_RANDOM = T(
    "Ahí hay un juego randomizado (semilla {seed}). Si sigues, se sustituye por la instalación normal. ¿Continuar?",
    "A randomized game is installed there (seed {seed}). Continuing replaces it with the normal install. Continue?")
T_ASK_UNKNOWN = T("Esa carpeta tiene archivos de otro mod. ¿Borrarlos e instalar?",
                  "That folder holds another mod's files. Delete them and install?")
T_ASK_UNKNOWN_MORE = T("No son de este instalador. Si sigues, se borra todo lo que hay en ella, sin copia.",
                       "They are not from this installer. Continuing deletes everything in it, with no backup.")
T_ASK_UNINSTALL = T(f"Se quitará {edition().name} de esa carpeta. ¿Continuar?",
                    f"{edition().name} will be removed from that folder. Continue?")
T_REMOVE_FOR_NOW = T(f"Quitar {edition().name} por ahora", f"Remove {edition().name} for now")
T_ASK_REMOVE = T(f"¿Quitar {edition().name} por ahora para jugar a MH4U sin el mod con tus mismos cazadores?",
                 f"Remove {edition().name} for now, to play MH4U without the mod with the same hunters?")
T_ASK_REMOVE_MORE = T(
    f"Lo que solo tiene {edition().name} (equipo superpuesto comprado, materiales nuevos, ajustes, caja de música) se "
    "guarda en una carpeta. Al instalarlo otra vez, vuelve solo.",
    f"What only {edition().name} has (Layered Gear bought, new materials, settings, the Jukebox) is kept in a folder. "
    "Installing it again brings it back.")
T_ASK_TITLE = T("Confirmar", "Confirm")

T_DONE_EMU = T("Listo. Reinicia la emulación para jugar.", "Done. Restart the emulation to play.")
T_DONE_SD = T(
    "Listo. Pon la tarjeta en la 3DS y activa «Enable game patching» en Luma (mantén SELECT al encender).",
    "Done. Put the card in the 3DS and enable \"Enable game patching\" in Luma (hold SELECT when powering on).")
T_DONE_EXPORT = T("Exportado en {folder}. Sigue los 3 pasos de arriba.",
                  "Exported to {folder}. Follow the 3 steps above.")
T_DONE_REMOVED = T("Desinstalado.", "Uninstalled.")
T_DONE_KEPT = T(
    f"Quitado. Los datos de {edition().name} están guardados en {{folder}}; al instalarlo otra vez vuelven solos. Ya "
    "puedes jugar a MH4U sin el mod: reinicia la emulación.",
    f"Removed. {edition().name}'s data is kept in {{folder}}; installing it again brings it back. You can play MH4U "
    "without the mod now: restart the emulation.")
T_DONE_KEPT_NOTHING = T(
    f"Quitado. Esa partida no tenía datos de {edition().name} que guardar. Reinicia la emulación.",
    f"Removed. That save held no {edition().name} data to keep. Restart the emulation.")
T_FAILED = T("No se pudo completar: {reason}", "Could not finish: {reason}")
T_NO_TARGET = T("Elige primero dónde instalar.", "Choose where to install first.")
T_FILES_FIRST = T("Elige primero los archivos del juego en la página Instalar.",
                  "Choose the game files on the Install page first.")

T_STATE_EMPTY = T("Vacío: no hay nada instalado.", "Empty: nothing is installed.")
T_STATE_OURS = T(f"{edition().name} instalado ({{kind}}{{seed}}).",
                 f"{edition().name} installed ({{kind}}{{seed}}).")
T_KIND_INSTALL = T("instalación normal", "normal install")
T_KIND_RANDOMIZER = T("randomizer", "randomizer")
T_STATE_UNKNOWN = T("Hay archivos de otro mod. Se pedirá confirmación antes de reemplazarlos.",
                    "There are files from another mod. You will be asked before they are replaced.")

# The PC port target (install/pc_port.py). The texts that name the game say its region, the one
# chosen (InstallPage._pc_region): `by_region` makes one T for each, with the adjective in Spanish's two genders
# ({m} juego, {f} actualización) and English's ({en}).
_REGION_WORDS = {"eur": ("europeo", "europea", "European"), "usa": ("americano", "americana", "American")}


def by_region(es: str, en: str) -> dict[str, T]:
    return {region: T(es.format(m=m, f=f), en.format(en=name)) for region, (m, f, name) in _REGION_WORDS.items()}


T_PC_STEP = T("Port de PC", "PC port")
T_PC_HELP = T("Una carpeta nueva o vacía (ahí se descarga el port) o la del port que ya tienes.",
              "A new or empty folder (the port is downloaded there) or the one of the port you have.")
T_PC_HELP_MORE = by_region(
    "Ahí se pone tu Monster Hunter 4 Ultimate {m} con su actualización 1.1, el programa del port hace el mod y, si "
    "quieres, se usan tu pack HD y tu partida. Después el port se actualiza solo al abrirlo.",
    "Your {en} Monster Hunter 4 Ultimate and its 1.1 update are put there, the port's program makes the mod and, if "
    "you want, your HD pack and your save are used. After that the port updates itself when it opens.")
T_PC_REGION = T("Versión del juego", "Game version")
T_PC_REGION_NAMES = {region: T(m.capitalize(), name) for region, (m, _, name) in _REGION_WORDS.items()}
T_PC_NEW = T("✓ El port de PC se descargará e instalará en esta carpeta.",
             "✓ The PC port will be downloaded and installed in this folder.")
T_PC_FOLDER = T("Carpeta del port", "Port folder")
T_PC_GAME = by_region("Monster Hunter 4 Ultimate {m}", "{en} Monster Hunter 4 Ultimate")
T_PC_UPDATE = by_region("Actualización 1.1 {f}", "{en} 1.1 update")
T_PC_UPDATE_MORE = {
    "usa": T("Algunos programas la llaman 1.3.0.", "Some programs call it 1.3.0."),
    "eur": T("Algunos programas la llaman 1.1.0.", "Some programs call it 1.1.0.")}
T_PC_PAIR = T("MH4U (Europa o América) y su actualización 1.1, ambos descifrados.",
              "Decrypted MH4U (Europe or USA) and its matching 1.1 update.")
T_WHY_PC_PAIR = T("Elige el juego y su actualización.", "Choose the game and its update.")
T_PC_UPDATE_ANY = T("Actualización 1.1", "1.1 update")
T_PC_FILES_HELP = by_region(
    "Necesitas el juego {m} y su actualización 1.1, ambos descifrados.",
    "You need the {en} game and its 1.1 update, both decrypted.")
T_PC_FILES_MORE = T("Valen .3ds, .cci, .cxi o .cia, o los juegos instalados en Azahar y Citra.",
                    "A .3ds, .cci, .cxi or .cia will do, or the games installed in Azahar and Citra.")
T_PC_EXTRAS = T("Extras", "Extras")
T_PC_EXTRAS_HELP = T("Puedes usar las texturas y la partida del emulador.",
                     "You can use your emulator’s textures and save.")
T_PC_HD = T("Usar mi pack de texturas HD", "Use my HD texture pack")
T_PC_HD_NONE = T("No hay uno del juego europeo ni del americano en tus emuladores.",
                 "There is none of the European or the American game in your emulators.")
T_PC_FILES = T("Archivos del juego en el port", "Game files in the port")
T_PC_LINK = T("Enlazar", "Link")
T_PC_LINK_DETAIL = T("No ocupan espacio de más. Solo se puede con el port en el mismo disco que tus archivos.",
                     "No extra space. Only possible with the port on the same disk as your files.")
T_PC_LINK_NEVER = T("Enlazar no se puede: el port está en otro disco que tus archivos.",
                    "Linking is not possible: the port is on another disk than your files.")
T_PC_COPY = T("Copiar ({size})", "Copy ({size})")
T_PC_COPY_DETAIL = T("Ocupan {size} más: son archivos aparte de los tuyos.",
                     "They take {size} more: files apart from yours.")
T_GB = T("unos {n} GB", "about {n} GB")
T_MB = T("unos {n} MB", "about {n} MB")
T_PC_SAVE = T("Copiar mi partida al port", "Copy my save into the port")
T_PC_SAVE_NOTE = T("La del emulador no se toca. Si el port ya tiene una, se pregunta antes.",
                   "The emulator's is not touched. If the port has one already, you are asked first.")
T_PC_SAVE_ITEM = T("{place}, {game} — jugada el {date}", "{place}, {game} — played on {date}")
T_PC_SAVE_ITEM_SD = T("{place} (carpeta {folder}), {game} — jugada el {date}",
                      "{place} (folder {folder}), {game} — played on {date}")
T_PC_SAVE_USA = T("juego americano", "American game")
T_PC_SAVE_EUR = T("juego europeo", "European game")
T_PC_ASK_SAVE = T("El port ya tiene una partida. ¿Sustituirla por la de {place}?",
                  "The port already has a save. Replace it with {place}'s?")
T_PC_ASK_SAVE_MORE = T(
    "Antes, el programa del port guarda la suya en su carpeta de copias (save_backups, en {folder}). Si respondes que "
    "no, se instala sin tocar la partida del port.",
    "Before that, the port's program keeps its own in its backups folder (save_backups, in {folder}). If you answer "
    "no, the install goes ahead without touching the port's save.")
T_PC_SAVE_NONE = T("No hay una partida con cazadores en tus emuladores.",
                   "There is no save with hunters in your emulators.")
T_PC_INSTALLED = T("El mod ya está instalado. Actualiza para aplicar tus cambios.",
                   "The mod is installed. Update to apply your changes.")
T_WHY_NO_PORT = T("Elige la carpeta del port de PC.", "Choose the PC port's folder.")
T_WHY_BAD_PORT = T("La carpeta del port no sirve (mira el motivo arriba).",
                   "The port's folder cannot be used (see the reason above).")
T_WHY_NO_PC_GAME = by_region("Falta el Monster Hunter 4 Ultimate {m}.",
                              "The {en} Monster Hunter 4 Ultimate is missing.")
T_WHY_BAD_PC_GAME = by_region("El juego {m} no sirve (mira el motivo arriba).",
                              "The {en} game cannot be used (see the reason above).")
T_WHY_NO_PC_UPDATE = by_region("Falta la actualización 1.1 {f}.", "The {en} 1.1 update is missing.")
T_WHY_BAD_PC_UPDATE = T("La actualización no sirve (mira el motivo arriba).",
                        "The update cannot be used (see the reason above).")
T_WHY_PC_MIXED = T("El juego y la actualización son de regiones distintas (mira el motivo arriba).",
                   "The game and the update are of different regions (see the reason above).")
T_DONE_PC = T("Listo. Abre MH4UHeavenfallPC.exe en la carpeta del port.",
              "Done. Open MH4UHeavenfallPC.exe in the port's folder.")
PC_STAGE_NAMES = {
    "start": T("Comprobando…", "Checking…"),
    "download": T("Descargando el port de PC…", "Downloading the PC port…"),
    "rom": T("Preparando los archivos del juego…", "Preparing the game files…"),
    "quests": T("Haciendo el mod…", "Making the mod…"),
    "write": T("Texturas HD…", "HD textures…"),
    "install": T("Copiando tu partida…", "Copying your save…"),
}

STAGE_NAMES = {
    "start": T("Preparando…", "Preparing…"),
    "rom": T("Leyendo el juego…", "Reading the game…"),
    "quests": T("Preparando misiones…", "Preparing quests…"),
    "write": T("Escribiendo archivos…", "Writing files…"),
    "equipment": T("Equipo…", "Equipment…"),
    "install": T("Copiando…", "Copying…"),
    "done": T("Listo", "Done"),
}

# ---- seams ----------------------------------------------------------------------------------------------------------
