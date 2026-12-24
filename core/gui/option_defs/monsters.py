"""Ported Monsters & Maps GUI option sections."""


from core.app.settings import (
    AlatreonMode, AlatreonMusic, GlavenusMode,
    GreatMaccaoMode, MizutsuneMode, ValstraxMode,
)
from core.gui.i18n import T
from core.gui.option_defs.types import Choice, Group, Option, Section

NEW_MONSTER_SECTIONS: tuple[Section, ...] = (
    Section(T("Monstruos de MH XX", "Monsters from MH XX"), (
        Group(T("Alatreon", "Alatreon"), (
            Option("alatreon", T("Alatreon", "Alatreon"),
                   T("Alatreon de Monster Hunter XX, con su modelo, sus ataques, su música y sus sonidos. "
                     "Elige dónde aparece.",
                     "Alatreon from Monster Hunter XX, with his model, attacks, music and sounds. Choose "
                     "where he appears."),
                   choices=(
                       Choice(AlatreonMode.OFF, T("No", "No")),
                       Choice(AlatreonMode.FINAL_BOSS, T("Jefe final", "Final boss"),
                              T("Su misión, en la Isla Ingle, sustituye a la misión urgente de Gogmazios de G★3 "
                                "(«Quagmire Quarrel») y se queda con sus recompensas. El randomizer no toca esa "
                                "misión y Alatreon no sale en ninguna otra.",
                                "His quest, on Ingle Isle, replaces Gogmazios' G★3 urgent quest (\"Quagmire "
                                "Quarrel\") and keeps its rewards. The randomizer leaves that quest alone and "
                                "Alatreon appears in no other.")),
                       Choice(AlatreonMode.EXTRA_QUEST, T("Misión extra", "Extra quest"),
                              T("Al superar la misión urgente de Gogmazios aparece una misión nueva de G★3, «El "
                                "triunfo del amanecer», con Alatreon en la Isla Ingle y las recompensas de la "
                                "misión de Gogmazios. Las demás misiones no cambian.",
                                "Clearing Gogmazios' urgent quest unlocks a new G★3 quest, \"Dawn's Triumph\", "
                                "with Alatreon on Ingle Isle and the rewards of Gogmazios' quest. The other quests "
                                "do not change.")),
                       Choice(AlatreonMode.RANDOMIZED, T("En el randomizer", "In the randomizer"),
                              T("Entra en el reparto de monstruos como uno del nivel más alto, solo en la Isla "
                                "Ingle (su mapa), en cualquier oleada, nunca con Fatalis carmesí y nunca dos veces "
                                "en una misión. Necesita «Randomizar misiones» y «Randomizar monstruos grandes»; "
                                "con mapas aleatorios y la Isla Ingle permitida sale más a menudo.",
                                "He joins the monster shuffle as one of the top tier, only on Ingle Isle (his map), "
                                "in any wave, never with Crimson Fatalis and never twice in a quest. Needs "
                                "\"Randomize quests\" and \"Randomize large monsters\"; with random maps and Ingle "
                                "Isle allowed he shows up more often.")),
                       Choice(AlatreonMode.FIELD_TRIP, T("En «Field Trip» (antiguo)", "In \"Field Trip\" (old)"),
                              T("Las primeras versiones: su misión sustituía a la de 1★ «Field Trip» (10110).",
                                "The first versions: his quest replaced the 1★ quest \"Field Trip\" (10110)."),
                              legacy=True),
                   )),
            Option("alatreon_music", T("Música", "Music"),
                   T("La música de su combate.", "The music of his fight."),
                   choices=(
                       Choice(AlatreonMusic.ORIGINAL, T("Original", "Original"),
                              T("Su tema de MH XX. Si su muerte termina la misión, suena el tema de "
                                "Alatreon abatido de Monster Hunter World.",
                                "His MH XX theme. If his death ends the quest, Monster Hunter World's "
                                "Alatreon slain theme plays.")),
                       Choice(AlatreonMusic.MODERN, T("Moderna", "Modern"),
                              T("Su tema de Monster Hunter World; con un 10 % de vida, «Proof of a Hero», y si su "
                                "muerte termina la misión, el tema de Fatalis abatido.",
                                "His Monster Hunter World theme; at 10 % health \"Proof of a Hero\", and if his "
                                "death ends the quest, the Fatalis slain theme.")),
                   ), requires="alatreon"),
        ), T("Se construye a partir de tu ROM descifrada de Monster Hunter XX (japonesa), que se elige en la página "
             "Instalar; el mod no lleva nada de ese juego. Es un monstruo nuevo, con su nombre, su icono "
             "(provisional) y su música; no sustituye a ningún otro.",
             "It is built from your decrypted Monster Hunter XX ROM (Japanese), chosen on the Install page; the mod "
             "carries nothing of that game. He is a new "
             "monster, with his own name, icon (a placeholder) and music; he replaces no other.")),
        Group(T("Mizutsune", "Mizutsune"), (
            Option("mizutsune", T("Mizutsune", "Mizutsune"),
                   T("Mizutsune de Monster Hunter XX, con su modelo, sus ataques, sus burbujas, su música y "
                     "sus sonidos. Cambia de zona por la Selva Jurásica como un monstruo de MH4U.",
                     "Mizutsune from Monster Hunter XX, with his model, attacks, bubbles, music and sounds. "
                     "He changes area on the Primal Forest as an MH4U monster does."),
                   choices=(
                       Choice(MizutsuneMode.OFF, T("No", "No")),
                       Choice(MizutsuneMode.QUESTS, T("Sus misiones", "His quests"),
                              T("Tres misiones nuevas de la sala de reunión, con Mizutsune en la Selva Jurásica: "
                                "rango bajo 3★, rango alto 6★ y rango G G★1, con las recompensas de las misiones de "
                                "Zinogre de ese rango. Aparecen al superar la misión urgente que abre su rango (o "
                                "su estrella). Las demás misiones no cambian.",
                                "Three new Gathering Hall quests with Mizutsune on the Primal Forest: low rank 3★, "
                                "high rank 6★ and G rank G★1, with the rewards of Zinogre's quests of that rank. "
                                "They show once the urgent quest that opens their rank (or star) is cleared. The "
                                "other quests do not change.")),
                       Choice(MizutsuneMode.RANDOMIZED, T("Solo en el randomizer", "Randomizer only"),
                              T("Entra en el reparto de monstruos un nivel por encima de Zinogre, en cualquier mapa "
                                "y con cualquier monstruo, sin misiones propias. Con «Los monstruos cambian de zona "
                                "en cualquier mapa» lo hace también en los mapas que Zinogre no recorre. Necesita "
                                "«Randomizar misiones» y «Randomizar monstruos grandes».",
                                "He joins the monster shuffle one tier above Zinogre, on any map and with any "
                                "monster, without quests of his own. With \"Monsters change area on any map\" he also "
                                "does on the maps Zinogre does not roam. Needs \"Randomize quests\" and \"Randomize "
                                "large monsters\".")),
                       Choice(MizutsuneMode.EXTENDED, T("Sus misiones, randomizadas", "His quests, randomized"),
                              T("Sus tres misiones existen y el randomizer las cambia como cualquier otra; además "
                                "entra en el reparto de monstruos. Necesita «Randomizar misiones» y «Randomizar "
                                "monstruos grandes» para entrar en el reparto.",
                                "His three quests exist and the randomizer changes them as any other; he also joins "
                                "the monster shuffle. Needs \"Randomize quests\" and \"Randomize large monsters\" to "
                                "join the shuffle.")),
                   )),
        ), T("Como Alatreon, se construye a partir de tu ROM de MH XX. Es un monstruo nuevo, con su nombre, "
             "su icono y su música; no sustituye a ningún otro.",
             "As Alatreon, he is built from your MH XX ROM. He is a new "
             "monster, with his own name, icon and music; he replaces no other.")),
        Group(T("Glavenus", "Glavenus"), (
            Option("glavenus", T("Glavenus", "Glavenus"),
                   T("Glavenus de Monster Hunter XX, con su modelo, sus ataques de fuego, su cola-espada, su "
                     "música y sus sonidos. Cambia de zona por el Hoyo Volcán y la Sima Hueca como un monstruo de "
                     "MH4U.",
                     "Glavenus from Monster Hunter XX, with his model, fire attacks, blade tail, music and "
                     "sounds. He changes area on the Volcanic Hollow and the Sunken Hollow as an MH4U monster does."),
                   choices=(
                       Choice(GlavenusMode.OFF, T("No", "No")),
                       Choice(GlavenusMode.QUESTS, T("Sus misiones", "His quests"),
                              T("Cuatro misiones nuevas de la sala de reunión: con Glavenus en el Hoyo Volcán, rango "
                                "bajo 3★, rango alto 6★ y rango G G★1, y una de rango G G★2 con Glavenus y Mizutsune "
                                "en la Sima Hueca (solo si Mizutsune está activado). Aparecen al superar la misión "
                                "urgente que abre su rango (la de G★2, al superar la de G★1). Las demás misiones "
                                "no cambian.",
                                "Four new Gathering Hall quests: with Glavenus on the Volcanic Hollow, low rank 3★, "
                                "high rank 6★ and G rank G★1, and a G rank G★2 one with Glavenus and Mizutsune on "
                                "the Sunken Hollow (only while Mizutsune is on). They show once the urgent quest "
                                "that opens their rank is cleared (the G★2 one, once the G★1 one is). The other "
                                "quests do not change.")),
                       Choice(GlavenusMode.RANDOMIZED, T("Solo en el randomizer", "Randomizer only"),
                              T("Entra en el reparto de monstruos en el nivel 4, en cualquier mapa y con cualquier "
                                "monstruo, sin misiones propias. Con «Los monstruos cambian de zona en cualquier "
                                "mapa» lo hace también en los mapas que Deviljho no recorre. Necesita «Randomizar "
                                "misiones» y «Randomizar monstruos grandes».",
                                "He joins the monster shuffle at tier 4, on any map and with any monster, without "
                                "quests of his own. With \"Monsters change area on any map\" he also does on the maps "
                                "Deviljho does not roam. Needs \"Randomize quests\" and \"Randomize large "
                                "monsters\".")),
                       Choice(GlavenusMode.EXTENDED, T("Sus misiones, randomizadas", "His quests, randomized"),
                              T("Sus misiones existen y el randomizer las cambia como cualquier otra; además entra "
                                "en el reparto de monstruos. Necesita «Randomizar misiones» y «Randomizar monstruos "
                                "grandes» para entrar en el reparto.",
                                "His quests exist and the randomizer changes them as any other; he also joins the "
                                "monster shuffle. Needs \"Randomize quests\" and \"Randomize large monsters\" to join "
                                "the shuffle.")),
                   )),
        ), T("Como los otros, se construye a partir de tu ROM de MH XX. Es un monstruo nuevo, con su nombre, "
             "su icono y su música; no sustituye a ningún otro.",
             "Like the others, he is built from your MH XX ROM. He is a new "
             "monster, with his own name, icon and music; he replaces no other.")),
        Group(T("Gran Maccao", "Great Maccao"), (
            Option("great_maccao", T("Gran Maccao", "Great Maccao"),
                   T("Gran Maccao de Monster Hunter XX, con su modelo, sus ataques, su música y sus sonidos. Cambia "
                     "de zona por la Estepa Ancestral, la Sima Hueca y la Selva Jurásica como un monstruo de MH4U.",
                     "Great Maccao from Monster Hunter XX, with his model, attacks, music and sounds. He changes "
                     "area on the Ancestral Steppe, the Sunken Hollow and the Primal Forest as an MH4U monster "
                     "does."),
                   choices=(
                       Choice(GreatMaccaoMode.OFF, T("No", "No")),
                       Choice(GreatMaccaoMode.QUESTS, T("Sus misiones", "His quests"),
                              T("Tres misiones nuevas de la sala de reunión, con el Gran Maccao en la Selva Jurásica: "
                                "rango bajo 2★, rango alto 4★ y rango G G★1, con las recompensas de las misiones de "
                                "Congalala, Gypceros púrpura y Najarala de ese rango. Aparecen al superar la misión "
                                "urgente que abre su rango (la de 2★, al superar «Bug Burger»). Las demás misiones "
                                "no cambian.",
                                "Three new Gathering Hall quests with Great Maccao on the Primal Forest: low rank 2★, "
                                "high rank 4★ and G rank G★1, with the rewards of the Congalala, Purple Gypceros "
                                "and Najarala quests of that rank. They show once the urgent quest that opens their "
                                "rank is cleared (the 2★ one, once \"Bug Burger\" is). The other quests do not "
                                "change.")),
                       Choice(GreatMaccaoMode.RANDOMIZED, T("Solo en el randomizer", "Randomizer only"),
                              T("Entra en el reparto de monstruos en el nivel 1, con cualquier monstruo, sin "
                                "misiones propias. Solo aparece en la Estepa Ancestral, la Sima Hueca y la Selva "
                                "Jurásica y en los mapas de una sola zona (arenas), donde sabe moverse. Necesita "
                                "«Randomizar misiones» y «Randomizar monstruos grandes».",
                                "He joins the monster shuffle at tier 1, with any monster, without quests of his "
                                "own. He only appears on the Ancestral Steppe, the Sunken Hollow and the Primal "
                                "Forest and on single-area maps (arenas), where he knows how to move. Needs "
                                "\"Randomize quests\" and \"Randomize large monsters\".")),
                       Choice(GreatMaccaoMode.EXTENDED, T("Sus misiones, randomizadas", "His quests, randomized"),
                              T("Sus misiones existen y el randomizer las cambia como cualquier otra; además entra "
                                "en el reparto de monstruos. Necesita «Randomizar misiones» y «Randomizar monstruos "
                                "grandes» para entrar en el reparto.",
                                "His quests exist and the randomizer changes them as any other; he also joins the "
                                "monster shuffle. Needs \"Randomize quests\" and \"Randomize large monsters\" to join "
                                "the shuffle.")),
                   )),
        ), T("Necesita además tu ROM descifrada de Monster Hunter XX (japonesa), que se elige en la página Instalar; "
             "el mod no lleva nada de ese juego. Es un monstruo nuevo, con su nombre, su icono y su música; no "
             "sustituye a ningún otro.",
             "It also needs your decrypted Monster Hunter XX ROM (Japanese), chosen on the Install page; the mod "
             "carries nothing of that game. He is a new monster, with his own name, icon and music; he replaces no "
             "other.")),
        Group(T("Valstrax", "Valstrax"), (
            Option("valstrax", T("Valstrax", "Valstrax"),
                   T("Valstrax de Monster Hunter XX, el dragón anciano que cae como un cometa, con su modelo, sus "
                     "ataques, su música y sus sonidos.",
                     "Valstrax from Monster Hunter XX, the elder dragon that falls like a comet, with his model, "
                     "attacks, music and sounds."),
                   choices=(
                       Choice(ValstraxMode.OFF, T("No", "No")),
                       Choice(ValstraxMode.QUESTS, T("Sus misiones", "His quests"),
                              T("Dos misiones nuevas de la sala de reunión, con el Valstrax en la Cima Torre: "
                                "rango alto 7★ y rango G G★2, con las recompensas de las misiones de Kushala Daora "
                                "de ese rango. Aparecen al superar la misión urgente que abre su rango («Mineral "
                                "exquisito» para la de 7★, «Vidente de espadas» para la de G★2). Las demás misiones "
                                "no cambian.",
                                "Two new Gathering Hall quests with Valstrax on the Tower Summit: high rank 7★ and "
                                "G rank G★2, with the rewards of the Kushala Daora quests of that rank. They show "
                                "once the urgent quest that opens their rank is cleared (\"Ore D'oeuvre\" for the "
                                "7★ one, \"Seer of Swords\" for the G★2 one). The other quests do not change.")),
                       Choice(ValstraxMode.RANDOMIZED, T("Solo en el randomizer", "Randomizer only"),
                              T("Entra en el reparto de monstruos en el nivel 7, con cualquier monstruo, sin "
                                "misiones propias. Necesita «Randomizar misiones» y «Randomizar monstruos grandes».",
                                "He joins the monster shuffle at tier 7, with any monster, without quests of his "
                                "own. Needs \"Randomize quests\" and \"Randomize large monsters\".")),
                       Choice(ValstraxMode.EXTENDED, T("Sus misiones, randomizadas", "His quests, randomized"),
                              T("Sus misiones existen y el randomizer las cambia como cualquier otra; además entra "
                                "en el reparto de monstruos. Necesita «Randomizar misiones» y «Randomizar monstruos "
                                "grandes» para entrar en el reparto.",
                                "His quests exist and the randomizer changes them as any other; he also joins the "
                                "monster shuffle. Needs \"Randomize quests\" and \"Randomize large monsters\" to join "
                                "the shuffle.")),
                   )),
        ), T("Necesita tu ROM descifrada de Monster Hunter XX (japonesa), como los demás de esta sección. Es un "
             "monstruo nuevo, con su nombre, su icono y su música; no sustituye a ningún otro.",
             "He needs your decrypted Monster Hunter XX ROM (Japanese), as the others in this section. He is a new "
             "monster, with his own name, icon and music; he replaces no other.")),
    ), inputs=("xx",)),
)
