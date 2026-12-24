"""Interface & QoL GUI option sections."""


from core.app.settings import (
    ButtonIcons, CheatAspect, HudScale,
)
from core.gui.i18n import T
from core.gui.option_defs.types import Choice, Group, Option, Section

INTERFACE_SECTIONS: tuple[Section, ...] = (
    Section(T("HUD", "HUD"), (
        Group(T("Tamaño del HUD", "HUD size"), (
            Option("hud_scale", T("Tamaño", "HUD size"),
                   T("Tamaño de lo que se dibuja sobre el juego en la pantalla superior. Cada elemento se encoge "
                     "hacia su esquina: reloj, vida, aguante, filo y medidores del arma, lista del grupo, selector de "
                     "objetos, minimapa, medidor de montar y avisos sobre los personajes.",
                     "How big the HUD is drawn over the game on the top screen. Each element shrinks towards its "
                     "corner: clock, health, stamina, sharpness and weapon gauges, party list, item selector, "
                     "minimap, mount gauge and the prompts over the characters."),
                   choices=(
                       Choice(HudScale.FULL, T("100 % (original)", "100% (original)")),
                       Choice(HudScale.P90, T("90 %", "90%")),
                       Choice(HudScale.P80, T("80 %", "80%")),
                       Choice(HudScale.P70, T("70 %", "70%")),
                       Choice(HudScale.P60, T("60 %", "60%"),
                              T("Difícil de leer en la pantalla de una 3DS.", "Hard to read on a 3DS screen.")),
                       Choice(HudScale.P50, T("50 %", "50%"),
                              T("Difícil de leer en la pantalla de una 3DS.", "Hard to read on a 3DS screen.")),
                   ), compact=True, emulator_only=True),
        ), T("Pensado para jugar en un monitor: cada elemento se encoge hacia su esquina. Solo funciona en el "
             "emulador.",
             "Meant for playing on a monitor: each element shrinks towards its corner. It only works in the "
             "emulator.")),
        Group(T("Pantalla única", "Single screen"), (
            Option("single_screen", T("Modo pantalla única",
                                      "Single Screen mode: touch screen menus on the top screen"),
                   T("Lo que la pantalla táctil muestra y hace falta para jugar se ve en la pantalla superior: la "
                     "lista de misiones (a la izquierda de la misión elegida, con su contador de páginas), los "
                     "ingredientes de la Cantina (junto a sus efectos), las preguntas de sí / no (como la de la "
                     "Herrería al fabricar) y el menú del título con las partidas guardadas. La pantalla táctil "
                     "sigue funcionando igual.",
                     "What you need from the touch screen appears on the top screen: the quest list (left of the "
                     "chosen quest, with its page counter), the Canteen's ingredients (beside their effects), yes "
                     "/ no questions (such as the Smithy's after forging) and the title menu with your saved "
                     "games. The touch screen still works as before."), emulator_only=True),
        ), T("Para jugar viendo solo la pantalla superior del emulador (por ejemplo, en un monitor). Solo funciona "
             "en el emulador; desactivado, el juego no se toca.",
             "For playing with only the emulator's top screen visible (e.g. on a monitor). It only works in the "
             "emulator; when off, the game is left untouched.")),
        Group(T("Iconos", "Icons"), (
            Option("new_monster_icons", T("Iconos propios, sin «?»", "Icons of their own, no \"?\""),
                   T("Los Fatalis (negro, carmesí y blanco) y Gogmazios reciben un icono propio en lugar de «?» "
                     "en el tablón, la cámara de objetivo y los menús, y las misiones de Dalamadur muestran su "
                     "cabeza y su cola. El Fatalis carmesí súper conserva el «?». Las imágenes son los PNG de "
                     "36×36 de core/interface/monster_icons/icons/ y se pueden sustituir.",
                     "The Fatalis (black, crimson and white) and Gogmazios get an icon of their own instead of "
                     "the \"?\" on the quest board, the target camera and the menus, and Dalamadur's quests show "
                     "its head and its tail. Super Crimson Fatalis keeps the \"?\". The images are the 36×36 PNGs "
                     "of core/interface/monster_icons/icons/ and can be replaced.")),
            Option("button_icons", T("Iconos de botones", "Button icons"),
                   T("Los botones que se ven en las pantallas del juego son los del mando que elijas. Siguen la "
                     "posición del botón: donde el juego enseña su A (a la derecha) sale la B de Xbox o el círculo de "
                     "PlayStation. Los textos siguen nombrando los botones de la 3DS. Se puede cambiar dentro del "
                     "juego, en «Ajustes del mod» del menú START.",
                     "The buttons shown on the game's screens are those of the controller you choose. They follow the "
                     "button's position: where the game shows its A (on the right), you see Xbox's B or PlayStation's "
                     "circle. The texts still name the 3DS's buttons. You can change it in the game, on the START "
                     "menu's Mod Settings page."),
                   choices=(
                       Choice(ButtonIcons.GAME, T("3DS (original)", "3DS (original)")),
                       Choice(ButtonIcons.XBOX, T("Xbox", "Xbox")),
                       Choice(ButtonIcons.XBOX_WHITE, T("Xbox, en blanco", "Xbox, white")),
                       Choice(ButtonIcons.PLAYSTATION, T("PlayStation", "PlayStation")),
                       Choice(ButtonIcons.PLAYSTATION_WHITE, T("PlayStation, en blanco", "PlayStation, white")),
                       Choice(ButtonIcons.STEAM_DECK, T("Steam Deck", "Steam Deck")),
                       Choice(ButtonIcons.STEAM_DECK_WHITE, T("Steam Deck, en blanco", "Steam Deck, white")),
                       Choice(ButtonIcons.SWITCH, T("Switch", "Switch")),
                       Choice(ButtonIcons.SWITCH_WHITE, T("Switch, en blanco", "Switch, white")),
                   ), compact=True),
        )),
    )),
    Section(T("Acciones", "Actions"), (
        Group(T("Otros y calidad de vida", "Other and quality of life"), (
            Option("quality_of_life", T("Activar este módulo", "Turn this module on"),
                   T("Incluye controles, menús y opciones de juego en grupo. Al desactivarlo también se retiran "
                     "sus filas de Ajustes del mod. Los trucos tienen su propio interruptor.",
                     "Includes controls, menus and co-op options. Turning it off also removes their Mod Settings "
                     "rows. Cheats have a separate switch.")),
            Option("quest_stars", T("Estrellas de misión", "Quest stars"),
                   T("Marca las misiones pendientes con una estrella roja si son clave o verde si desbloquean otras.",
                     "Show a red star for key quests and a green star for quests that unlock others until cleared.")),
            Option("scene_skip", T("Saltar escenas", "Scene skip"),
                   T("Mientras suena una escena del juego (la historia, los pueblos, la sala de reunión, las llegadas "
                     "a un sitio nuevo), mantener A la reproduce al cuádruple de velocidad y START la salta: va "
                     "treinta veces más rápido hasta que acaba, así que todo lo que hace la escena ocurre igual. "
                     "Nunca actúa en una sala multijugador. La página «Ajustes del mod» del menú START tiene su fila.",
                     "While one of the game's scenes plays (the story, the towns, the Gathering Hall, arrivals "
                     "somewhere new), holding A plays it at four times its speed and START skips it: it runs thirty "
                     "times faster until it ends, so everything the scene does still happens. It never acts in a "
                     "multiplayer room. The START menu's Mod Settings page has its row.")),
        )),
        Group(T("Wyporio", "Wyporium"), (
            Option("rare_exchange", T("Canjear raros", "Rare Materials Exchange"),
                   T("El Wyporio tiene una línea nueva, «Canjear raros»: eliges un material raro de un monstruo "
                     "y entregas varios de los objetos que sueltan los monstruos que lo sueltan, de su mismo rango, "
                     "hasta completar los que pide; el material raro llega al baúl. "
                     "Pensada para el equipo superpuesto, que pide esos materiales.",
                     "The Wyporium gets a new line, \"Rare Materials Exchange\": pick a monster's rare "
                     "material and hand over several of the items dropped by the monsters that drop it, of the same "
                     "rank, until you have given the amount it asks; the rare material arrives in the "
                     "item box. Made for Layered Gear, which asks for those materials.")),
        )),
    )),
    Section(T("Música", "Music"), (
        Group(T("Monster Hunter World", "Monster Hunter World"), (
            Option("mhw_fatalis_music", T("Música de World para Fatalis negro y carmesí",
                                          "World's music for Black and Crimson Fatalis"),
                   T("Su tema de batalla pasa a ser el de Fatalis de Monster Hunter World; con la mitad de la vida "
                     "suena su segunda fase, y con un 10 % «Proof of a Hero». Si llegó a «Proof of a Hero» y su "
                     "muerte termina la misión, suena el tema de Fatalis abatido en lugar de la música de misión "
                     "completada. Fatalis blanco y Fatalis carmesí súper no cambian.",
                     "Their battle theme becomes Monster Hunter World's Fatalis theme; at half health its second "
                     "phase plays, and at 10 % \"Proof of a Hero\". If \"Proof of a Hero\" played and their death "
                     "ends the quest, World's Fatalis slain theme plays instead of the quest complete music. White "
                     "Fatalis and Crimson Fatalis (Super) do not change.")),
        ), T("La música viene con el randomizer.", "The music comes with the randomizer.")),
        Group(T("Caja de música", "Jukebox"), (
            Option("jukebox", T("Caja de música", "Jukebox"),
                   T("El Ayudante tiene una línea nueva, «Caja de música»: elige una canción de la música del juego "
                     "(temas de los pueblos, las zonas y los monstruos), que suena sin parar, o haz listas, en "
                     "orden o al azar, para que suenen en los pueblos en lugar de su música. Su menú también puede "
                     "ponerlas en las salas de reunión.",
                     "The Housekeeper gets a new line, \"Jukebox\": pick one song of the game's music (town, area "
                     "and monster themes), which plays without end, or make playlists, in order or shuffled, to play "
                     "in the towns instead of their own music. Its menu can play them in the Gathering Halls too.")),
            Option("jukebox_xx", T("Canciones de MH XX", "MH XX's songs"),
                   T("Con la ROM de MH XX, la caja de música también tiene sus temas de monstruos, zonas, pueblos y "
                     "salas, en categorías propias (los que suenan igual que los de MH4U no se repiten). Sin la ROM "
                     "de XX no cambia nada.",
                     "With MH XX's ROM, the Jukebox also has its monster, area, town and hall themes, in "
                     "categories of their own (those that sound as MH4U's are not repeated). Without XX's ROM "
                     "nothing changes."),
                   requires="jukebox"),
            Option("battle_music", T("Música de combate", "Battle music"),
                   T("La caja de música también elige la música de los combates: una canción o una lista para todos, "
                     "para un mapa o para un monstruo. Lo que dejes sin elegir suena como en el juego. Los "
                     "mapas sin música de combate tienen el tema de la Arena Forlorn de MH XX.",
                     "The Jukebox also picks the music of fights: a song or a playlist for all of them, for a map or "
                     "for a monster. What you leave unset plays as in the game. The maps without battle music "
                     "get MH XX's Forlorn Arena theme."),
                   requires="jukebox"),
        ), T("La canción y las listas se guardan con la partida.", "The song and the playlists are saved with your "
                                                                    "game.")),
    )),
    Section(T("Aspecto", "Looks"), (
        Group(T("Equipo superpuesto", "Layered gear"), (
            Option("layered_equipment", T("Equipo superpuesto", "Layered gear"),
                   T("La herrería tiene una entrada nueva, «Equipo superpuesto», con pantallas como las de la "
                     "forja para armaduras, armas y Felynes: cada aspecto se compra una vez con "
                     "materiales y dinero y se lleva sin cambiar lo que llevas puesto. Tu cazador lo lleva "
                     "en el pueblo y en las misiones, y se guarda con la partida; Y lo prueba en el modelo "
                     "(el stick lo gira).",
                     "The Smithy gets a new line, \"Layered Gear\", with forge-style screens for armor, weapons "
                     "and Felynes: each look is bought once with materials and money and worn "
                     "without changing what you wear. Your hunter wears it in the village and in quests, "
                     "and it is kept with the save; Y tries it on the model (the stick turns it).")),
            Option("layered_by_rank", T("Desbloquear por rango", "Unlock by rank"),
                   T("Los aspectos de rango bajo y los trueques nuevos del Wyporio están desde el principio; los "
                     "de rango alto, tras la misión urgente de ★3 del Gremio (o la de ★7 de la Caravana); los de "
                     "rango G, tras la urgente que abre Dundorma. Desactivado, todos los aspectos y trueques "
                     "están desde el principio.",
                     "Low rank looks and the Wyporium's new trades are there from the start; high rank ones come "
                     "after the Hall's ★3 urgent quest (or the Caravan's ★7); G rank ones after the urgent quest "
                     "that opens Dundorma. Off, every look and trade is there from the start."),
                   requires="layered_equipment"),
        )),
        Group(T("Pack de texturas HD", "HD texture pack"), (
            Option("hd_pack", T("Compatibilidad con pack de texturas HD", "HD texture pack compatibility"),
                   T("Si el emulador tiene un pack de texturas HD del juego, la instalación añade a su carpeta las "
                     "versiones HD de lo que dibuja el mod: las marcas del árbol de armas, la rueda de objetos, los "
                     "números de daño y la pista de cambio de objetivo, y adapta las imágenes del pack que el mod "
                     "cambia. Los archivos del pack no se tocan. Desactivada, se quita lo que se añadió.",
                     "If the emulator has an HD texture pack of the game, installing adds to its folder HD versions "
                     "of what the mod draws: the weapon tree's marks, the item wheel, the damage numbers and the "
                     "target switch hint, and adapts the pack's pictures the mod changes. The pack's files are never "
                     "touched. Off, what was added is removed."),
                   emulator_only=True),
        ), T("Solo funciona en el emulador.", "It only works in the emulator.")),
    )),
    Section(T("Trucos", "Cheats"), (
        Group(T("Activar trucos", "Enable cheats"), (
            Option("cheats_enabled", T("Activar trucos", "Enable cheats"),
                   T("Con la casilla marcada, el menú START (tercera página, Ajustes del mod) muestra el grupo de "
                     "trucos. Desmarcada, el mod no lleva ninguno. En el emulador decide esta casilla; en la 3DS, "
                     "el interruptor está en Más > Trucos del lanzador.",
                     "With the box ticked, the START menu (third page, Mod Settings) shows the cheats group. "
                     "Unticked, the mod has none. In the emulator this box decides; on a 3DS the switch is the "
                     "launcher's More > Cheats.")),
        ), warning=T("Los trucos dan una ventaja injusta en las misiones. No juegues en multijugador sin avisar a los "
                     "demás cazadores de que los llevas.",
                     "Cheats give an unfair advantage in quests. Never play in multiplayer without telling the other "
                     "hunters you use them.")),
        Group(T("Proporción de la imagen (EXPERIMENTAL)", "Aspect ratio (EXPERIMENTAL)"), (
            Option("cheat_aspect_allowed", T("Permitir otras proporciones (EXPERIMENTAL)",
                                             "Allow other aspect ratios (EXPERIMENTAL)"),
                   T("Activa la lista de proporciones, que es experimental, y su lista dentro del juego: menú START, "
                     "tercera página, Ajustes del mod.",
                     "Turns on the list of aspect ratios, which is experimental, and its list inside the game: START "
                     "menu, third page, Mod Settings."),
                   emulator_only=True),
            Option("cheat_aspect_ratio", T("Proporción", "Aspect ratio"),
                   T("Ajusta el juego a la forma de la imagen del emulador, para que nada se vea estirado.",
                     "Fits the game to the shape of the emulator's picture, so nothing looks stretched."),
                   choices=(
                       Choice(CheatAspect.OFF, T("5:3, la del juego", "5:3, the game's own")),
                       *(Choice(ratio, T(ratio.value, ratio.value)) for ratio in CheatAspect
                         if ratio is not CheatAspect.OFF),
                   ), requires="cheat_aspect_allowed", compact=True, emulator_only=True),
        ), T("El emulador debe mostrar la imagen con esa forma: en Azahar, Single Screen con Stretch. Elige aquí la "
             "que vayas a usar: dentro del juego, los fondos y algunas filas siguen en la de la instalación. Solo "
             "funciona en el emulador.",
             "The emulator must show the picture in that shape: in Azahar, Single Screen with Stretch. Choose here the "
             "one you will use: inside the game, backgrounds and some rows stay at the installed one. It only works "
             "in the emulator."),
              warning=T("⚠ EXPERIMENTAL: las proporciones distintas de 5:3 aún están en pruebas. Menús, indicaciones y "
                        "fondos pueden verse descolocados o estirados. Por favor, informa de cualquier problema que "
                        "veas.",
                        "⚠ EXPERIMENTAL: aspect ratios other than 5:3 are still being tested. Menus, prompts and "
                        "backgrounds may be out of place or stretched. Please report any problem you see.")),
    )),
)
