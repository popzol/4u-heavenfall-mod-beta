"""Declarative description of the GUI's options (toolkit-independent; the Qt pages build widgets from it).

`AREAS` is the catalogue of every option: each area (quests, equipment...) has sections, each section groups, each
group options bound to `Settings` fields, with their bilingual texts. The Qt GUI shows parts of it, chosen by
curated/gui_presets.json: `RANDOMIZER_AREAS` (the Randomizer page) and `INSTALL_SECTIONS` (the Options page); the
rest is fixed for a new run. To expose a new setting, add an `Option` here and
place its field in gui_presets.json; `tests/gui/test_gui_options.py` fails if a `Settings` field is missing or in two
places, an enum value has no choice or a text is not translated.

This module imports no GUI toolkit, so it can be tested headless.
"""

from dataclasses import replace

from core.app import presets
from core.gui.i18n import EMPTY, T
from core.gui.option_defs.types import (  # noqa: F401
    Area, Choice, Group, Hint, Option, Section, STAT_CHOICES, STAT_MODES_HELP, stat,
)
from core.gui.option_defs.quests import QUEST_SECTIONS
from core.gui.option_defs.equipment import EQUIPMENT_SECTIONS
from core.gui.option_defs.interface import INTERFACE_SECTIONS
from core.gui.option_defs.new_game import NEW_GAME_SECTIONS
from core.gui.option_defs.monsters import NEW_MONSTER_SECTIONS

AREAS: tuple[Area, ...] = (
    Area(T("Misiones", "Quests"), QUEST_SECTIONS,
         Option("randomize_quests", T("Randomizar misiones", "Randomize quests"),
                T("Desactivado, las misiones quedan como en el juego original y se ignoran todas las opciones de "
                  "esta pestaña.",
                  "When off, quests stay as in the original game and every option of this tab is ignored."))),
    Area(T("Equipo", "Equipment"), EQUIPMENT_SECTIONS,
         Option("randomize_equipment", T("Randomizar equipo", "Randomize equipment"),
                T("Desactivado, el equipo queda como en el juego original (el ejecutable no se parchea por esto) y "
                  "se ignoran todas las opciones de esta pestaña.",
                  "When off, equipment stays as in the original game (the executable is not patched for it) and "
                  "every option of this tab is ignored."))),
    Area(T("Partida nueva", "New game"), NEW_GAME_SECTIONS),
    Area(T("Extra", "Extra"), INTERFACE_SECTIONS),
    Area(T("Monstruos adicionales", "Additional monsters"), NEW_MONSTER_SECTIONS,
         Option("additional_monsters", T("Monstruos adicionales", "Additional monsters"),
                T("Desactivado, no se añade ningún monstruo y se ignoran todas las opciones de esta pestaña.",
                  "When off, no monster is added and every option of this tab is ignored."))),
)
SECTIONS: tuple[Section, ...] = (QUEST_SECTIONS + EQUIPMENT_SECTIONS + NEW_GAME_SECTIONS + INTERFACE_SECTIONS
                                 + NEW_MONSTER_SECTIONS)


def area_options(area: Area) -> list[Option]:
    """The options of an area's sections (not its master switch)."""
    return [option for section in area.sections for group in section.groups for option in group.options]


def hidden_on_console() -> set[str]:
    """The fields the 3DS platform hides: the emulator-only options and those that require one of them."""
    hidden = {option.field for option in all_options() if option.emulator_only}
    grown = True
    while grown:
        more = {option.field for option in all_options() if option.requires in hidden}
        grown = not more <= hidden
        hidden |= more
    return hidden


def area_masters() -> list[Option]:
    return [area.master for area in AREAS if area.master]


def all_options() -> list[Option]:
    return area_masters() + [option for section in SECTIONS for group in section.groups for option in group.options]


def all_texts() -> list[T]:
    """Every translatable text of the option panels (for tests)."""
    texts = [area.title for area in AREAS]
    for master in area_masters():
        texts += [master.label, master.tooltip]
    for section in SECTIONS:
        texts.append(section.title)
        for group in section.groups:
            texts.append(group.title)
            if group.description is not EMPTY:
                texts.append(group.description)
            if group.hint:
                texts += [group.hint.on, group.hint.off]
            for option in group.options:
                texts += [t for t in (option.label, option.tooltip) if t is not EMPTY]
                for choice in option.choices:
                    texts += [t for t in (choice.label, choice.tooltip) if t is not EMPTY]
    return texts


# --- The GUI (Qt): the installer's options and the randomizer's areas ---------------------------------------
# Which field goes where is decided by curated/gui_presets.json (presets.py): what a new run fixes has no widget, the
# installer's options live in INSTALL_SECTIONS only, and the randomizer shows the rest. The panels above are the
# catalogue they are cut from.

def _filter(sections: tuple[Section, ...], keep) -> tuple[Section, ...]:
    """The sections with only the options whose field `keep(field)` accepts, then without the empty groups and
    sections. A `requires` / `also_with` / hint field that is gone no longer constrains the option (a fixed field
    is not a choice)."""
    def option(o: Option) -> Option:
        changes = {}
        if o.requires is not None and not keep(o.requires):
            changes["requires"] = None
        if o.also_with is not None and not keep(o.also_with):
            changes["also_with"] = None
        return replace(o, **changes) if changes else o

    def group(g: Group) -> Group | None:
        options = tuple(option(o) for o in g.options if keep(o.field))
        if not options:
            return None
        hint = g.hint
        if hint is not None:
            fields = tuple(f for f in hint.fields if keep(f))
            hint = replace(hint, fields=fields) if fields else None
        return replace(g, options=options, hint=hint)

    result = []
    for section in sections:
        groups = tuple(g for g in map(group, section.groups) if g)
        if groups:
            result.append(replace(section, groups=groups))
    return tuple(result)


def prune(sections: tuple[Section, ...], drop: set[str]) -> tuple[Section, ...]:
    """The sections without the options of the fields in `drop`, and without the groups and sections left empty.
    What required or hinted at a dropped field no longer does."""
    return _filter(sections, lambda field: field not in drop)


def _find(field: str) -> Option:
    return next(o for o in all_options() if o.field == field)


# The tabs of an edition's modules (gui_presets.json install.modules), by module key
MODULE_TITLES = {
    "single_screen": T("Pantalla única", "Single screen"),
    "layered_gear": T("Equipo superpuesto", "Layered gear"),
    "quality_of_life": T("Otros / calidad de vida", "Other / QoL"),
    "cheats": T("Trucos", "Cheats"),
}


def module_sections(sections: tuple[Section, ...], layout: dict[str, list[str]]) -> tuple[Section, ...]:
    """One tab per module of `layout` (presets.modules: its switch first, then what it holds), in its order: the groups
    of `sections` holding its options, the switch's group first, each option that requires nothing now requiring the
    switch. Names without an option (rows of the START menu's page only) show nothing."""
    groups = [group for section in sections for group in section.groups]
    result = []
    for key, members in layout.items():
        switch, wanted = members[0], set(members)

        def under(option: Option, switch: str = switch) -> Option:
            return option if option.field == switch or option.requires else replace(option, requires=switch)
        kept = [replace(g, options=tuple(under(o) for o in g.options if o.field in wanted)) for g in groups]
        kept = sorted((g for g in kept if g.options), key=lambda g: g.options[0].field != switch)
        result.append(Section(MODULE_TITLES[key], tuple(kept)))
    return tuple(result)


def _install_sections() -> tuple[Section, ...]:
    kept = set(presets.section("install_options"))
    sections = _filter(INTERFACE_SECTIONS + NEW_GAME_SECTIONS + NEW_MONSTER_SECTIONS, lambda field: field in kept)
    if presets.modules():
        sections = module_sections(sections, presets.modules())
    links = presets.install_links()
    swaps = {}
    if presets.intro_skip_stop() == "arrival":     # the skip stops at the arrival in Val Habar
        swaps["skip_intro"] = Option(
            "skip_intro", T("Saltar el prólogo", "Skip the prologue"),
            T("Un personaje nuevo empieza al llegar a Val Habar, sin el prólogo en el barco de arena. Recibe lo que "
              "daba el prólogo (1500z y la armadura inicial puesta); la charla del Caravanero, el registro en el "
              "Gremio y el tutorial de la caravana siguen como en el juego original.",
              "A new character starts on arriving in Val Habar, without the prologue on the sand ship. It gets what "
              "the prologue gave (1500z and the starting armor, worn); the Caravaneer's first talk, the Guild "
              "registration and the caravan tutorial stay as in the original game."))
    elif links.get("skip_intro"):                  # the skip that also skips the caravan tutorial says so
        swaps["skip_intro"] = Option(
            "skip_intro", T("Empezar en Val Habar con la caravana hecha", "Start in Val Habar with the caravan done"),
            T("Un personaje nuevo empieza directamente en Val Habar, ya registrado en el Gremio, sin el prólogo, las "
              "escenas de llegada y la presentación del Gran Salón. Recibe 1500z, la armadura inicial y RC 1, y ya "
              "tiene hecho el tutorial de la caravana: el primer Felyne es su compañero, con el equipo puesto, listo "
              "para las misiones de la caravana.",
              "A new character starts in Val Habar, already registered with the Guild, without the prologue, the "
              "arrival scenes and the Gathering Hall introduction. It gets 1500z, the starting armor and HR 1, and "
              "the caravan tutorial is already done: the first Felyne is the partner, equipped and ready for the "
              "caravan quests."),
            links=tuple(links["skip_intro"]))
    result = []
    for section in sections:
        groups = []
        for g in section.groups:
            options = tuple(swaps.get(o.field, o) for o in g.options)
            groups.append(replace(g, options=options))
        result.append(replace(section, groups=tuple(groups), inputs=()))
    return tuple(result)


def _alatreon_option() -> Option:
    """The randomizer's one Alatreon option: the retired choices (gui_presets.json `legacy_choices`) last."""
    option = _find("alatreon")
    legacy = presets.legacy_choices().get("alatreon", [])
    choices = [replace(c, legacy=c.legacy or c.value.value in legacy) for c in option.choices]
    return replace(option, choices=tuple(sorted(choices, key=lambda c: c.legacy)))


def _randomizer_areas() -> tuple[Area, ...]:
    drop = presets.fixed_fields("randomizer") | presets.installer_fields() | {"alatreon"}
    new_monsters = Section(T("Monstruos nuevos", "New monsters"), (
        Group(T("Alatreon", "Alatreon"), (_alatreon_option(),),
              T("Se construye a partir de tu ROM descifrada de MH XX. «Jefe final» es lo recomendado.",
                "It is built from your decrypted MH XX ROM. \"Final boss\" is the recommended one.")),
    ))
    return (
        Area(AREAS[0].title, prune(QUEST_SECTIONS, drop) + (new_monsters,), AREAS[0].master),
        Area(AREAS[1].title, prune(EQUIPMENT_SECTIONS, drop), AREAS[1].master),
    )


INSTALL_SECTIONS: tuple[Section, ...] = _install_sections()
RANDOMIZER_AREAS: tuple[Area, ...] = _randomizer_areas()
