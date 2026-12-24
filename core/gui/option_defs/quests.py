"""Quest randomizer GUI option sections."""


from core.app.settings import (
    DuplicateMode, FrenzyChance, Frequency, ProgressionMode,
    RewardSource, StructureMode, SubQuestMode, TextMode,
)
from core.gui.i18n import T
from core.gui.option_defs.types import Choice, Group, Option, Section

QUEST_SECTIONS: tuple[Section, ...] = (
    Section(T("Monstruos grandes", "Large monsters"), (
        Group(T("Monstruos", "Monsters"), (
            Option("randomize_monsters", T("Randomizar monstruos grandes", "Randomize large monsters"),
                   T("Sustituye los monstruos grandes de cada misión respetando las reglas del motor del juego.",
                     "Replaces the large monsters of every quest while respecting the game engine's rules.")),
        ), T("Dragones de final, monstruos con cinemática y Dalamadur se colocan siempre donde el juego los admite.",
             "Finale dragons, cutscene monsters and Dalamadur are always placed where the game supports them.")),
        Group(T("Estructura de oleadas", "Wave structure"), (
            Option("structure", requires="randomize_monsters", choices=(
                Choice(StructureMode.KEEP, T("Mantener la original", "Don't change"),
                       T("Mismo número de oleadas y de monstruos por oleada que la misión original.",
                         "Same number of waves and monsters per wave as the original quest.")),
                Choice(StructureMode.KEEP_PROGRESSION,
                       T("Mantener solo en misiones clave", "Don't change in key quests"),
                       T("Las misiones clave y urgentes conservan su estructura; el resto se genera al azar.",
                         "Key and urgent quests keep their structure; all others are generated at random.")),
                Choice(StructureMode.RANDOM, T("Aleatoria", "Random"),
                       T("Número de oleadas y de monstruos por oleada al azar.",
                         "Random number of waves and monsters per wave.")),
            )),
        )),
        Group(T("Monstruos repetidos", "Repeated monsters"), (
            Option("duplicates", requires="randomize_monsters", choices=(
                Choice(DuplicateMode.NEVER, T("Nunca", "Never"),
                       T("Todos los monstruos de una misión son distintos.", "Every monster in a quest is different.")),
                Choice(DuplicateMode.ALLOWED, T("Permitidos", "Allowed"),
                       T("El mismo monstruo puede aparecer varias veces, al azar.",
                         "The same monster may appear several times, at random.")),
                Choice(DuplicateMode.ONLY_IF_ORIGINAL, T("Solo si la original los repetía (antigua)",
                                                         "Only where the original did (old)"),
                       T("Opción retirada: con estructura aleatoria repetía el mismo monstruo en todos los huecos. "
                         "Solo aparece en partidas creadas con ella; elige otra para dejar de usarla (cambia todas "
                         "las misiones).",
                         "Retired option: with a random structure it repeated the same monster in every slot. It "
                         "only shows in games made with it; pick another to stop using it (it changes every "
                         "quest)."),
                       legacy=True),
            )),
        )),
        Group(T("Progresión de dificultad", "Difficulty progression"), (
            Option("progression", requires="randomize_monsters", choices=(
                Choice(ProgressionMode.BALANCED, T("Equilibrada", "Balanced"),
                       T("Cada monstruo se sustituye por otro de dificultad similar (±2 niveles).",
                         "Each monster is replaced by one of similar difficulty (±2 tiers).")),
                Choice(ProgressionMode.PROGRESSIVE, T("Progresiva", "Progressive"),
                       T("La dificultad de los monstruos se pondera según el rango de la misión. Al menos una "
                         "misión ★1 del Gremio tiene como objetivo un monstruo fácil.",
                         "Monster difficulty is weighted by the quest's rank. At least one ★1 Gathering Hall quest "
                         "targets an easy monster.")),
                Choice(ProgressionMode.NONE, T("Sin progresión", "No progression"),
                       T("Cualquier monstruo puede aparecer en cualquier misión.",
                         "Any monster can appear in any quest.")),
            )),
            Option("adjust_stats", T("Ajustar la vida a la dificultad", "Scale health to difficulty"),
                   T("Un monstruo más fuerte que el sustituido recibe más vida que él, pero menos de la suya, sobre "
                     "todo al principio; uno más débil, la suya. Con monstruos añadidos, cada uno tiene menos vida. "
                     "Las partes se rompen como en el rango de la misión. El ataque es el de la misión original.",
                     "A monster stronger than the one it replaces gets more health than it, but less than its "
                     "own, above all early on; a weaker one, its own. With added monsters, each has less health. "
                     "Parts break as at the quest's rank. Attack stays the original quest's."),
                   requires="randomize_monsters"),
        )),
        Group(T("Monstruos coléricos", "Frenzied monsters"), (
            Option("frenzy_chance", choices=(
                Choice(FrenzyChance.NEVER, T("Nunca", "Never"),
                       T("No se añade el virus Colérico a ningún monstruo.",
                         "No monster gets the Frenzy virus.")),
                Choice(FrenzyChance.RARE, T("Poco frecuentes (2 %)", "Rare (2 %)"),
                       T("Cada monstruo grande que puede estar colérico tiene un 2 % de estarlo, por separado.",
                         "Each large monster that can be frenzied has a 2 % chance of it, on its own.")),
                Choice(FrenzyChance.COMMON, T("Frecuentes (6 %)", "Common (6 %)"),
                       T("Cada monstruo grande que puede estar colérico tiene un 6 % de estarlo, por separado.",
                         "Each large monster that can be frenzied has a 6 % chance of it, on its own.")),
            )),
            Option("keep_frenzy", T("Mantener los coléricos originales", "Keep the original frenzied monsters"),
                   T("Los monstruos que el juego original pone coléricos siguen siéndolo tras randomizar. "
                     "Sin esto, solo estarán coléricos los que salgan del azar de arriba. Los monstruos Apex "
                     "no cambian.",
                     "The monsters the original game makes frenzied stay frenzied after randomizing. Without it, "
                     "only the ones rolled above are frenzied. Apex monsters are not changed.")),
        ), T("Solo las especies que el juego original pone coléricas (nunca dragones ancianos ni Apex).",
             "Only species the original game makes frenzied (never elder dragons or Apex).")),
    )),
    Section(T("Mapas", "Maps"), (
        Group(T("Mapas", "Maps"), (
            Option("randomize_maps", T("Randomizar mapas", "Randomize maps"),
                   T("Traslada las misiones a otros mapas junto con sus monstruos pequeños y ajustes de zona.",
                     "Moves quests to other maps together with their small monsters and area settings.")),
            Option("always_music", T("Evitar mapas sin música", "Avoid maps without music"),
                   T("Solo usa mapas sin música de zona si todos los monstruos tienen su propio tema.",
                     "Only uses maps without area music if every monster has its own theme."),
                   requires="randomize_maps"),
            Option("one_monster_per_wave_on_arenas",
                   T("Un monstruo por oleada en arenas", "One monster per wave in arenas"),
                   T("No traslada a una arena las misiones con varios monstruos simultáneos.",
                     "Does not move quests with simultaneous monsters to an arena."),
                   requires="randomize_maps"),
            Option("monster_routes", T("Los monstruos cambian de zona en cualquier mapa",
                                       "Monsters change area on any map"),
                   T("Coloca a cada monstruo en zonas desde las que puede moverse y, en los mapas donde no tiene "
                     "rutas propias, le da rutas por las zonas grandes del mapa: todo monstruo que se mueve en el "
                     "juego original se mueve en cualquier mapa. Los monstruos enormes (Fatalis, Gogmazios, "
                     "Akantor, Ukanlos) van solo a zonas donde caben. Sin esto, un monstruo en un mapa que no "
                     "conoce se queda toda la misión en su zona. Las zonas "
                     "de cada mapa y de cada monstruo se editan en core/game/data/curated/monster_areas.json.",
                     "Places each monster in areas it can move from and, on maps where it has no routes of its "
                     "own, gives it routes through the map's big areas: every monster that moves in the original "
                     "game moves on any map. The huge monsters (Fatalis, Gogmazios, Akantor, Ukanlos) only go to "
                     "areas they fit in. Without this, a monster on a map it does not know stays in its area for "
                     "the whole quest. The areas of each map and each "
                     "monster are edited in core/game/data/curated/monster_areas.json.")),
        )),
        Group(T("Arenas", "Arenas"), (
            Option("arena_maps", requires="randomize_maps", choices=(
                Choice(Frequency.NEVER, T("Nunca", "Never"),
                       T("Ninguna misión se traslada a una arena.", "No quest is moved to an arena.")),
                Choice(Frequency.RARE, T("Ocasionales", "Occasional"),
                       T("Las arenas aparecen con menos frecuencia.", "Arenas appear less often.")),
                Choice(Frequency.NORMAL, T("Frecuentes", "Common"),
                       T("Las arenas aparecen con la misma frecuencia que cualquier otro mapa.",
                         "Arenas appear as often as any other map.")),
            )),
        ), T("Mapas pequeños de una sola zona, como la Arena o el Gran Mar.",
             "Small single-area maps, such as the Arena or the Great Sea.")),
        Group(T("Bosque Eterno", "Everwood"), (
            Option("everwood", requires="randomize_maps", choices=(
                Choice(Frequency.NEVER, T("Nunca", "Never"),
                       T("Recomendado hasta que se compruebe en el juego.", "Recommended until verified in-game.")),
                Choice(Frequency.RARE, T("Ocasional", "Occasional"), T("Experimental.", "Experimental.")),
                Choice(Frequency.NORMAL, T("Frecuente", "Common"),
                       T("Experimental: las zonas del Bosque Eterno se generan proceduralmente.",
                         "Experimental: Everwood areas are generated procedurally.")),
            )),
        )),
    )),
    Section(T("Objetivos y textos", "Objectives & text"), (
        Group(T("Objetivo principal", "Main objective"), (
            Option("capture_quests", T("Misiones de captura", "Capture quests"),
                   T("Cada misión cuyo único objetivo es un monstruo grande que se puede capturar, solo en la "
                     "misión, tiene un 5 % de pasar a ser de captura.",
                     "Each quest whose only target is a large monster that can be captured, alone in the quest, "
                     "has a 5 % chance of becoming a capture quest.")),
        )),
        Group(T("Submisiones", "Subquests"), (
            Option("sub_quests", choices=(
                Choice(SubQuestMode.KEEP, T("Mantener las originales", "Don't change"),
                       T("Cada misión conserva su submisión. Si su monstruo ya no está en la misión, pasa a "
                         "otro de los monstruos.",
                         "Every quest keeps its subquest. If its monster is no longer in the quest, it moves to "
                         "another of the quest's monsters.")),
                Choice(SubQuestMode.DISABLE, T("Desactivadas", "Disabled"),
                       T("Las misiones no tienen submisión.", "Quests have no subquest.")),
                Choice(SubQuestMode.RANDOMIZE, T("Romper una parte", "Break a part"),
                       T("La submisión consiste en romper una parte de uno de los monstruos de la misión.",
                         "The subquest asks you to break a part of one of the quest's monsters.")),
            )),
        )),
        Group(T("Textos de las misiones", "Quest text"), (
            Option("text", choices=(
                Choice(TextMode.KEEP, T("Sin cambios", "Don't change"),
                       T("El tablón muestra los textos originales.", "The quest board shows the original text.")),
                Choice(TextMode.REPLACE_NAMES, T("Sustituir nombres", "Replace names"),
                       T("Actualiza los nombres de los monstruos en título y descripción. Cuando cambian los "
                         "monstruos o la misión pasa a ser de captura, el objetivo principal y la condición de "
                         "fallo se escriben con las frases del juego original y nombran a todos: «Caza una A», "
                         "«Captura una A y un B» o, con tres o más, «Caza a todos los monstruos grandes». En los "
                         "cinco idiomas.",
                         "Updates monster names in title and description. When the monsters change or the quest "
                         "becomes a capture, the main objective and the failure condition are written with the "
                         "game's own sentences and name all of them: “Hunt a A”, “Capture a A and a B” or, with "
                         "three or more, “Hunt all large monsters”. In all five languages.")),
                Choice(TextMode.REGENERATE, T("Regenerar", "Regenerate"),
                       T("Como «Sustituir nombres», y además reescribe con esas frases el objetivo principal y la "
                         "condición de fallo aunque los monstruos de la misión no cambien.",
                         "Like “Replace names”, and also rewrites the main objective and the failure condition "
                         "with those sentences even when the quest's monsters stay the same.")),
            )),
        )),
    )),
    Section(T("Recompensas y suministros", "Rewards & supplies"), (
        Group(T("Recompensas", "Rewards"), (
            Option("randomize_rewards", T("Randomizar recompensas", "Randomize rewards"),
                   T("Las recompensas entregan materiales de monstruo del rango de la misión, hasta 5 por hueco.",
                     "Rewards hand out monster materials of the quest's rank, up to 5 per slot.")),
            Option("reward_source", requires="randomize_rewards", choices=(
                Choice(RewardSource.QUEST_MONSTERS_AND_RANK,
                       T("Monstruos de la misión y rango", "Quest monsters and rank"),
                       T("Casi todo lo que sueltan los monstruos de la misión en su rango, con sus probabilidades, "
                         "y algún material más del rango.",
                         "Mostly what the quest's monsters drop in its rank, with their chances, and a few more "
                         "materials of the rank.")),
                Choice(RewardSource.RANK, T("Cualquiera del rango", "Any from the rank"),
                       T("Materiales al azar con la rareza del rango de la misión.",
                         "Random materials with the rarity of the quest's rank.")),
            )),
        )),
        Group(T("Suministros", "Supplies"), (
            Option("randomize_supplies", T("Randomizar suministros", "Randomize supplies"),
                   T("Cada hueco de la caja de suministros contiene un consumible al azar en su cantidad máxima, "
                     "casi siempre útil (curas, bombas, trampas, piedras de afilar...) y casi nunca basura. Cada caja "
                     "lleva al menos una cura, y la misión cambia el resto: bombas de luz con monstruos voladores, "
                     "bombas boñiga con varios monstruos en una oleada, la bebida del clima en mapas calurosos o "
                     "fríos, trampas en las capturas. El mapa se conserva siempre. Cada caja se ordena: mapa "
                     "primero, luego por id de objeto y los huecos vacíos al final.",
                     "Each supply box slot holds a random consumable in its maximum quantity, almost always a useful "
                     "one (healing, bombs, traps, whetstones...) and almost never junk. Every box holds at least one "
                     "healing item, and the quest changes the rest: Flash Bombs with flying monsters, Dung Bombs "
                     "with several monsters in a wave, the climate's drink on hot or cold maps, traps in captures. "
                     "The map is always kept. Each box is sorted: Map first, then by item id, empty slots last.")),
            Option("gunner_supplies", T("Munición para artilleros", "Gunner ammo"),
                   T("Al menos 4 huecos de los baúles (inicial y reabastecimiento) llevan munición o revestimientos "
                     "distintos al azar, en stack lleno. Si hay menos huecos, todos.",
                     "At least 4 slots of the supply boxes (initial and refills) hold different random ammo or "
                     "coatings, in full stacks. With fewer slots, all of them."),
                   requires="randomize_supplies"),
        )),
    )),
    Section(T("Otros monstruos", "Other monsters"), (
        Group(T("Monstruos pequeños", "Small monsters"), (
            Option("randomize_small_monsters", T("Randomizar monstruos pequeños", "Randomize small monsters"),
                   T("Intercambia especies pequeñas dentro de su grupo: herbívoros, raptores e insectos.",
                     "Swaps small species within their group: herbivores, raptors and insects.")),
        )),
        Group(T("Intrusos", "Intruders"), (
            Option("randomize_intruders", T("Randomizar intrusos", "Randomize intruders"),
                   T("Cambia los monstruos que pueden irrumpir en la misión. Nunca se usan dragones de final "
                     "ni monstruos con cinemática.",
                     "Changes the monsters that may intrude on the quest. Finale dragons and cutscene monsters "
                     "are never used.")),
        )),
    )),
)
