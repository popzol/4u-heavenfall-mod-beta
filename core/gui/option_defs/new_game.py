"""New Game & Starting Kit GUI option sections."""


from core.gui.i18n import T
from core.gui.option_defs.types import Group, Option, Section

NEW_GAME_SECTIONS: tuple[Section, ...] = (
    Section(T("Objetos iniciales", "Starting items"), (
        Group(T("Caja de objetos", "Item box"), (
            Option("starting_kit", T("Kit inicial", "Starting kit"),
                   T("Al crear una partida nueva, la caja de objetos trae un kit fijo, el mismo para todos: "
                     "pociones, megapociones, bebidas frías y calientes, piedras de afilar, bolas de pintura, "
                     "trampas, bombas tranquilizantes, drogas, filetes, carne cruda y herramientas de la mejor "
                     "calidad, la mayoría ×99, además de los objetos originales. Los sets de objetos no cambian.",
                     "When you create a new game, the item box holds a fixed kit, the same for everyone: "
                     "potions, mega potions, cool and hot drinks, whetstones, paintballs, traps, tranq bombs, "
                     "drugs, steaks, raw meat and the best gathering tools, most of them ×99, plus the original "
                     "items. The item sets do not change.")),
        ), T("Solo afecta a las partidas que se creen con el mod puesto; las existentes no cambian.",
             "Only saves created with the mod installed are affected; existing ones do not change.")),
    )),
    Section(T("Inicio de la partida", "Game start"), (
        Group(T("Prólogo", "Prologue"), (
            Option("skip_intro", T("Saltar la introducción", "Skip the intro"),
                   T("Un personaje nuevo empieza directamente en Val Habar, ya registrado en el Gremio: sin el "
                     "prólogo en el barco de arena, sin las escenas de llegada y registro y sin la presentación del "
                     "Gran Salón. Recibe lo que daba el prólogo (1500z y la armadura inicial puesta) y RC 1; el "
                     "Gran Salón y el juego en línea están disponibles desde el principio. La caravana y sus "
                     "misiones siguen como en el juego original.",
                     "A new character starts in Val Habar, already registered with the Guild: no prologue on the "
                     "sand ship, no arrival and registration scenes and no Gathering Hall introduction. It gets what "
                     "the prologue gave (1500z and the starting armor, worn) and HR 1; the Gathering Hall and online "
                     "play are open from the start. The caravan and its quests stay as in the original game.")),
            Option("skip_caravan_tutorial", T("Saltar el tutorial de la caravana", "Skip the caravan tutorial"),
                   T("Solo con «Saltar la introducción». El personaje nuevo ya tiene hecho lo que deja el tutorial "
                     "de la caravana: la charla del Caravanero y sus misiones iniciales (101 y 102) y las misiones de "
                     "entrenamiento completadas, y el primer Felyne ya es su compañero, con el equipo puesto, listo "
                     "para las misiones de la caravana. La caravana sigue en ★1.",
                     "Only with \"Skip the intro\". The new character already has what the caravan tutorial leaves: "
                     "the Caravaneer's talk, his first two quests (101 and 102) and the Training quests done, and "
                     "the first Felyne is already the partner, equipped and ready for the caravan quests. The "
                     "caravan stays at ★1."),
                   requires="skip_intro"),
        ), T("Solo afecta a los personajes que se creen con el mod puesto; las partidas existentes no cambian.",
             "Only characters created with the mod installed are affected; existing saves do not change.")),
    )),
)
