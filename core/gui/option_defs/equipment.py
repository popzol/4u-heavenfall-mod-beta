"""Equipment & reward GUI option sections."""


from core.app.settings import (
    ArmorSkillMode, ModelMode, PalicoModelMode,
)
from core.gui.i18n import T
from core.gui.option_defs.types import Choice, Group, Hint, Option, Section, STAT_MODES_HELP, stat

EQUIPMENT_SECTIONS: tuple[Section, ...] = (
    Section(T("Recetas", "Recipes"), (
        Group(T("Recetas de creación y mejora", "Create and upgrade recipes"), (
            Option("randomize_recipes", T("Randomizar recetas", "Randomize recipes"),
                   T("Cada receta de creación y de mejora pide 1 a 2 materiales distintos en rango bajo, 1 a 3 en "
                     "alto y 1 a 4 en G, cada uno de 1 a 4 veces. Al menos uno es parte de un monstruo grande del "
                     "rango del equipo; los demás pueden ser partes de monstruos pequeños, minerales o huesos. Las "
                     "mejoras de glaive insecto solo admiten 2.",
                     "Every create and upgrade recipe asks for 1 to 2 different materials in low rank, 1 to 3 in "
                     "high and 1 to 4 in G, each 1 to 4 times. At least one is a part of a large monster of the "
                     "equipment's rank; the others may be parts of small monsters, ores or bones. Insect Glaive "
                     "upgrades only hold 2.")),
        ), T("Solo se usan materiales que el juego original ya pide en ese rango y que no son difíciles de "
             "conseguir (probabilidad de obtención máxima de al menos 10 %).",
             "Only materials the original game already asks for in that rank and that are not hard to get "
             "(best drop chance of at least 10%) are used.")),
    )),
    Section(T("Armas", "Weapons"), (
        Group(T("Estadísticas", "Stats"), (
            Option("randomize_weapon_stats", T("Randomizar estadísticas de armas", "Randomize weapon stats"),
                   T("Los valores cambian en el juego y en los menús.",
                     "Values change both in game and in the menus.")),
            stat("weapon_attack", T("Ataque", "Attack"), "randomize_weapon_stats",
                 T("Ataque del arma, el que se ve en los menús. Con Progresivo, las armas iniciales tienen un "
                   "10 % más.",
                   "Weapon attack, as shown in the menus. With Progressive, the starting weapons get 10% more.")),
            stat("weapon_affinity", T("Afinidad", "Affinity"), "randomize_weapon_stats",
                 T("Probabilidad de golpe crítico (negativa: golpes más débiles). Progresivo no cambia las "
                   "armas con 0 %.",
                   "Critical hit chance (negative: weaker hits). Progressive leaves weapons at 0% unchanged.")),
            stat("weapon_defense", T("Bonus de defensa", "Defense bonus"), "randomize_weapon_stats",
                 T("Defensa extra que dan algunas armas. Progresivo no se la añade a las que no la tienen.",
                   "Extra defense some weapons give. Progressive does not add it to weapons without it.")),
            stat("weapon_slots", T("Huecos de joya", "Decoration slots"), "randomize_weapon_stats",
                 T("Huecos para joyas (0 a 3). Con Progresivo, un arma con huecos gana o pierde uno de vez en "
                   "cuando.",
                   "Slots for decorations (0 to 3). With Progressive, a weapon with slots gains or loses one "
                   "now and then.")),
            stat("weapon_sharpness", T("Afilado", "Sharpness"), "randomize_weapon_stats",
                 T("Progresivo: los colores de cada perfil de afilado se alargan o acortan hasta un 20 % (los "
                   "perfiles los comparten varias armas); las armas iniciales tienen el afilado de su tercera mejora, "
                   "con algo de verde, y sus mejoras nunca uno peor. Aleatorio: el afilado de otra arma de la misma "
                   "clase y rango.",
                   "Progressive: the colors of each sharpness profile grow or shrink by up to 20% (profiles are "
                   "shared by several weapons); the starting weapons get the sharpness of their third upgrade, with "
                   "some green, and their upgrades never a worse one. Random: the sharpness of another weapon of the "
                   "same class and rank.")),
        ), STAT_MODES_HELP, Hint(
            ("randomize_quests", "randomize_rewards"),
            T("Recomendado: Aleatorio. Las recompensas están randomizadas y dan materiales de todo el rango desde "
              "el principio, así que el orden de las mejoras del juego original ya no guía la partida.",
              "Recommended: Random. Rewards are randomized and hand out materials of the whole rank from the start, "
              "so the original game's upgrade order no longer guides the game."),
            T("Recomendado: Progresivo. Las recompensas no están randomizadas, así que avanzas como en el juego "
              "original y el equipo sigue mejorando al subir de rango.",
              "Recommended: Progressive. Rewards are not randomized, so you progress as in the original game and "
              "gear keeps improving as you rank up."))),
        Group(T("Elemento y estado", "Element and status"), (
            stat("weapon_element", T("Valor", "Value"), "randomize_weapon_stats",
                 T("Valor del elemento o estado de las armas que lo tienen.",
                   "Element or status value of the weapons that have one.")),
            Option("weapon_element_type", T("Cambiar el tipo", "Change the type"),
                   T("Las armas con elemento o estado reciben otro distinto (fuego, agua, rayo, hielo, dragón, "
                     "veneno, parálisis, sueño o nitro).",
                     "Weapons with an element or status get a different one (fire, water, thunder, ice, dragon, "
                     "poison, paralysis, sleep or blast)."),
                   requires="randomize_weapon_stats"),
            Option("weapon_element_add_remove", T("Añadir y quitar", "Add and remove"),
                   T("Cualquier arma puede ganar o perder su elemento o estado, en la misma proporción que las "
                     "armas de su clase y rango en el juego original.",
                     "Any weapon may gain or lose its element or status, in the same proportion as the weapons of "
                     "its class and rank in the original game."),
                   requires="randomize_weapon_stats"),
        ), T("No afecta a las ballestas, que usan munición.", "Does not affect bowguns, which use ammo.")),
        Group(T("Mejoras", "Upgrades"), (
            Option("weapon_upgrades_improve", T("Las mejoras siempre mejoran", "Upgrades always improve"),
                   T("Cada mejora tiene más ataque que el arma de la que viene, y no menos afinidad, defensa, "
                     "huecos, afilado ni valor del mismo elemento. Si el tope del rango no deja sitio, se baja el "
                     "arma anterior.",
                     "Every upgrade has more attack than the weapon it comes from, and no less affinity, defense, "
                     "slots, sharpness or value of the same element. If the rank cap leaves no room, the previous "
                     "weapon is lowered."),
                   requires="randomize_weapon_stats"),
            Option("weapon_upgrades_keep_element", T("Las evoluciones naturales conservan el elemento",
                                                     "Natural evolutions keep the element"),
                   T("La evolución natural de un arma es la mejora que en el juego original sigue su línea (mismo "
                     "elemento o, si no, el nombre más parecido). Con esta opción hereda el elemento o estado "
                     "del arma; las demás ramas pueden cambiarlo.",
                     "A weapon's natural evolution is the upgrade that continues its line in the original game "
                     "(same element or, failing that, the most similar name). With this option it inherits the "
                     "weapon's element or status; the other branches may change it."),
                   requires="randomize_weapon_stats"),
        ), T("Ninguna estadística supera nunca el máximo original de su clase de arma y rango (bajo, alto o G).",
             "No stat ever goes above the original maximum of its weapon class and rank (low, high or G).")),
    )),
    Section(T("Armaduras", "Armor"), (
        Group(T("Estadísticas", "Stats"), (
            Option("randomize_armor_stats", T("Randomizar estadísticas de armaduras", "Randomize armor stats"),
                   T("Los valores cambian en el juego y en los menús.",
                     "Values change both in game and in the menus.")),
            stat("armor_defense", T("Defensa", "Defense"), "randomize_armor_stats",
                 T("Defensa base de cada pieza (sin mejorar).", "Base defense of each piece (not upgraded).")),
            stat("armor_resistances", T("Resistencias elementales", "Elemental resistances"), "randomize_armor_stats",
                 T("Resistencias a fuego, agua, rayo, hielo y dragón; cada una cambia por separado.",
                   "Fire, water, thunder, ice and dragon resistances; each one changes on its own.")),
            stat("armor_slots", T("Huecos de joya", "Decoration slots"), "randomize_armor_stats",
                 T("Huecos para joyas (0 a 3). Con Progresivo, una pieza con huecos gana o pierde uno de vez en "
                   "cuando.",
                   "Slots for decorations (0 to 3). With Progressive, a piece with slots gains or loses one now "
                   "and then.")),
        ), STAT_MODES_HELP),
        Group(T("Habilidades", "Skills"), (
            Option("armor_skills", choices=(
                Choice(ArmorSkillMode.KEEP, T("No cambiar", "Don't change"),
                       T("Cada pieza conserva sus habilidades.", "Every piece keeps its skills.")),
                Choice(ArmorSkillMode.SAME_SUM, T("Misma suma de puntos", "Same point total"),
                       T("Cada pieza conserva el total de sus puntos de habilidad, repartido entre habilidades al "
                         "azar. Las piezas sin habilidades siguen sin ellas.",
                         "Every piece keeps the total of its skill points, spread over random skills. Pieces "
                         "without skills stay without them.")),
                Choice(ArmorSkillMode.CHAOTIC, T("Caótico", "Chaotic"),
                       T("Todas las piezas reciben habilidades y puntos al azar; los valores altos son cada vez "
                         "más raros.",
                         "Every piece gets random skills and points; high values are increasingly rare.")),
            )),
            Option("armor_skill_max_count", T("Habilidades por pieza (máximo)", "Skills per piece (maximum)"),
                   T("Cada pieza recibe entre 1 y este número de habilidades (el juego admite hasta 5)."
                     " Si no estás seguro, se recomienda dejar el valor por defecto.",
                     "Each piece gets between 1 and this many skills (the game holds up to 5)."
                     " If unsure, leaving the default is recommended."),
                   minimum=1, maximum=5, requires="armor_skills"),
            Option("armor_skill_min_points", T("Puntos mínimos por habilidad", "Minimum points per skill"),
                   T("Puntos mínimos de cada habilidad positiva (0 cuenta como 1). Si no estás seguro, se "
                     "recomienda dejar el valor por defecto.",
                     "Minimum points of each positive skill (0 counts as 1). If unsure, leaving the default is "
                     "recommended."),
                   minimum=0, maximum=15, requires="armor_skills"),
            Option("armor_skill_max_points", T("Puntos máximos por habilidad", "Maximum points per skill"),
                   T("Puntos máximos de cada habilidad positiva (en el juego original rara vez pasan de 5)."
                     " Si no estás seguro, se recomienda dejar el valor por defecto.",
                     "Maximum points of each positive skill (in the original game they rarely exceed 5)."
                     " If unsure, leaving the default is recommended."),
                   minimum=1, maximum=20, requires="armor_skills"),
            Option("armor_skills_no_negative", T("Sin habilidades negativas", "No negative skills"),
                   T("Ninguna pieza recibe habilidades negativas. Ojo: cada punto negativo se compensa con un "
                     "punto positivo más, así que permitirlas también da más habilidades positivas.",
                     "No piece gets negative skills. Note: every negative point is compensated with one more "
                     "positive point, so allowing them also gives more positive skills."),
                   requires="armor_skills"),
            Option("armor_skills_shared_variants", T("Compartir entre Espadachín y Artillero",
                                                      "Share between Blademaster and Gunner"),
                   T("Las versiones de Espadachín y Artillero de una misma pieza reciben las mismas habilidades "
                     "nuevas.",
                     "The Blademaster and Gunner versions of a piece get the same new skills."),
                   requires="armor_skills"),
        ), T("Como mucho una habilidad negativa por pieza.", "At most one negative skill per piece.")),
    )),
    Section(T("Equipo OP", "OP equipment"), (
        Group(T("Límites del juego", "Game limits"), (
            Option("allow_op_equipment", T("Permitir equipo OP", "Allow OP equipment"),
                   T("Quita la comprobación del juego que rechaza las misiones (\"No puedes aceptar estos datos de "
                     "misión\") cuando llevas puesta una pieza con defensa de 180 o más (contando mejoras), una "
                     "resistencia de 10 o más, o un arma por encima de sus topes. Con la opción activada puedes "
                     "entrar a cualquier misión con cualquier arma y armadura, y las estadísticas de armadura "
                     "aleatorias ya no se limitan a esos valores.",
                     "Removes the game's check that refuses quests (\"You can't accept this quest data\") when you "
                     "wear a piece with 180 or more defense (counting upgrades), a resistance of 10 or more, or a "
                     "weapon past its limits. With it on you can enter any quest with any weapon and armor, and "
                     "random armor stats are no longer kept under those values.")),
        ), T("Desactivada, el randomizer mantiene la armadura por debajo de los límites para que las misiones "
             "se puedan aceptar.",
             "When off, the randomizer keeps armor under the limits so quests can be accepted.")),
    )),
    Section(T("Modelos", "Models"), (
        Group(T("Aspecto", "Looks"), (
            Option("randomize_models", T("Randomizar modelos", "Randomize models"),
                   T("Cambia el aspecto de armas y armaduras por el de otra de la misma clase o parte.",
                     "Changes the look of weapons and armor to that of another of the same class or part.")),
            Option("models_use_each_once", T("Usar cada modelo una sola vez", "Use each model only once"),
                   T("Se usan todos los modelos y ninguno se repite mientras sea posible.",
                     "Every model is used and none is repeated while possible."),
                   requires="randomize_models"),
            Option("mhgen_models", T("Modelos de MH XX", "MH XX models"),
                   T("Añade al sorteo las armas y armaduras de MH XX que MH4U no tiene (unas 1500), y al "
                     "equipo superpuesto una línea «MH XX» con ellas y otra con el equipo de Felyne de MH XX para "
                     "tus gatos. Necesita la ROM descifrada de Monster Hunter XX (japonesa). Por familias, solo "
                     "las armaduras.",
                     "Adds MH XX's weapons and armor that MH4U lacks (about 1500) to the draw, and to layered "
                     "equipment an \"MH XX\" line with them and another with MH XX's Felyne gear for your cats. "
                     "Needs your decrypted Monster Hunter XX ROM (Japanese). By families, armor only."),
                   requires="randomize_models", also_with="layered_equipment"),
        )),
        Group(T("Modo", "Mode"), (
            Option("model_mode", requires="randomize_models", choices=(
                Choice(ModelMode.FAMILIES, T("Por familias", "By families"),
                       T("Cada línea de armas toma los modelos de otra, en orden: el arma más básica recibe el "
                         "aspecto más básico. Cada conjunto de armadura toma el aspecto de otro conjunto.",
                         "Each weapon line takes the models of another, in order: the most basic weapon gets the "
                         "most basic look. Each armor set takes the look of another set.")),
                Choice(ModelMode.CHAOTIC, T("Caótico", "Chaotic"),
                       T("Cada pieza recibe cualquier modelo de su clase de arma o parte de armadura.",
                         "Each piece gets any model of its weapon class or armor part.")),
            )),
        )),
    )),
    Section(T("Felyne", "Felyne"), (
        Group(T("Recetas Felyne", "Felyne recipes"), (
            Option("randomize_palico_recipes", T("Randomizar recetas", "Randomize recipes"),
                   T("Cada arma y armadura Felyne pide materiales del rango de la pieza con las mismas reglas que el "
                     "equipo de cazador.",
                     "Every Felyne weapon and armor piece asks for materials of its rank with the same rules as "
                     "hunter gear.")),
        )),
        Group(T("Armas Felyne", "Felyne weapons"), (
            Option("randomize_palico_weapon_stats", T("Randomizar estadísticas de armas", "Randomize weapon stats"),
                   T("Los valores cambian en el juego y en los menús.",
                     "Values change both in game and in the menus.")),
            stat("palico_weapon_attack", T("Ataque", "Attack"), "randomize_palico_weapon_stats",
                 T("Ataque cuerpo a cuerpo; el de bumerán cambia en la misma proporción.",
                   "Melee attack; the boomerang attack changes in the same proportion.")),
            stat("palico_weapon_affinity", T("Afinidad", "Affinity"), "randomize_palico_weapon_stats",
                 T("Probabilidad de golpe crítico. Progresivo no cambia las armas con 0 %.",
                   "Critical hit chance. Progressive leaves weapons at 0% unchanged.")),
            stat("palico_weapon_element", T("Valor del elemento", "Element value"), "randomize_palico_weapon_stats",
                 T("Valor del elemento de las armas que lo tienen.", "Element value of the weapons that have one.")),
            stat("palico_weapon_defense", T("Bonus de defensa", "Defense bonus"), "randomize_palico_weapon_stats",
                 T("Defensa extra que dan algunas armas. Progresivo no se la añade a las que no la tienen.",
                   "Extra defense some weapons give. Progressive does not add it to weapons without it.")),
            Option("palico_weapon_element_type", T("Cambiar el elemento", "Change the element"),
                   T("Las armas con elemento reciben otro distinto (fuego, agua, rayo, hielo o dragón).",
                     "Weapons with an element get a different one (fire, water, thunder, ice or dragon)."),
                   requires="randomize_palico_weapon_stats"),
            Option("palico_weapon_element_add_remove", T("Añadir y quitar elemento", "Add and remove element"),
                   T("Cualquier arma puede ganar o perder su elemento, en la misma proporción que las armas Felyne "
                     "de su rango en el juego original.",
                     "Any weapon may gain or lose its element, in the same proportion as the Felyne weapons of its "
                     "rank in the original game."),
                   requires="randomize_palico_weapon_stats"),
        ), STAT_MODES_HELP),
        Group(T("Armaduras Felyne", "Felyne armor"), (
            Option("randomize_palico_armor_stats", T("Randomizar estadísticas de armaduras",
                                                     "Randomize armor stats"),
                   T("Los valores cambian en el juego y en los menús.",
                     "Values change both in game and in the menus.")),
            stat("palico_armor_defense", T("Defensa", "Defense"), "randomize_palico_armor_stats",
                 T("Defensa de cada casco y torso.", "Defense of each head and body piece.")),
            stat("palico_armor_resistances", T("Resistencias elementales", "Elemental resistances"),
                 "randomize_palico_armor_stats",
                 T("Resistencias a fuego, agua, rayo, hielo y dragón de cada pieza; las del conjunto son la suma "
                   "de casco y torso.",
                   "Fire, water, thunder, ice and dragon resistances of each piece; a set's are head plus body.")),
        ), STAT_MODES_HELP),
        Group(T("Aspecto Felyne", "Felyne looks"), (
            Option("randomize_palico_models", T("Randomizar modelos", "Randomize models"),
                   T("Cambia el aspecto de armas y armaduras Felyne por el de otras del mismo tipo.",
                     "Changes the look of Felyne weapons and armor to that of others of the same kind.")),
            Option("palico_model_mode", requires="randomize_palico_models", choices=(
                Choice(PalicoModelMode.FULL_SET, T("Conjunto completo", "Whole set"),
                       T("Arma, casco y torso de un tema toman juntos el aspecto de otro tema (p. ej. todo lo de "
                         "Kut-Ku pasa a verse como Rathalos).",
                         "A theme's weapon, head and body take the look of another theme together (e.g. all the "
                         "Kut-Ku gear looks like Rathalos).")),
                Choice(PalicoModelMode.SEPARATE, T("Armas y armaduras por separado", "Weapons and armor apart"),
                       T("Las armas cambian entre sí y los conjuntos de armadura (casco y torso) entre sí.",
                         "Weapons swap among themselves and armor sets (head and body) among themselves.")),
                Choice(PalicoModelMode.CHAOTIC, T("Caótico", "Chaotic"),
                       T("Cada pieza recibe cualquier modelo de su tipo.", "Each piece gets any model of its kind.")),
            )),
            Option("palico_models_use_each_once", T("Usar cada modelo una sola vez", "Use each model only once"),
                   T("Se usan todos los modelos y ninguno se repite mientras sea posible.",
                     "Every model is used and none is repeated while possible."),
                   requires="randomize_palico_models"),
        )),
    )),
)
