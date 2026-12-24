"""GUI option dataclasses and shared stat-scaling helpers."""

from dataclasses import dataclass
from enum import Enum

from core.app.settings import (
    StatMode,
)
from core.gui.i18n import EMPTY, T


@dataclass(frozen=True)
class Choice:
    value: Enum
    label: T
    tooltip: T = EMPTY
    legacy: bool = False             # retired value: only shown while a loaded game (fix mode) has it; list it last


@dataclass(frozen=True)
class Option:
    field: str                       # Settings attribute
    label: T = EMPTY
    tooltip: T = EMPTY
    choices: tuple[Choice, ...] = ()  # radio buttons for enum fields
    minimum: int = 0                 # stepper for int fields
    maximum: int = 0
    step: int = 1
    requires: str | None = None      # Settings field that must be on (bool) or not on its first choice (enum)
    also_with: str | None = None     # a bool Settings field that enables it too, whatever `requires` and its area
    compact: bool = False            # enum shown as a labelled drop-down instead of radio buttons
    range_to: str | None = None      # int pair "between N and M": `field` is N, this Settings field is M
    emulator_only: bool = False      # not available on a real 3DS (hidden on the "3DS" platform; EMULATOR_ONLY)
    links: tuple[str, ...] = ()      # other Settings fields the widget writes with the same value


@dataclass(frozen=True)
class Hint:
    """A recommendation under a group's description that follows other settings: `on` while every one of `fields`
    is on (bool) or not on its first choice (enum), else `off`."""
    fields: tuple[str, ...]
    on: T
    off: T


@dataclass(frozen=True)
class Group:
    title: T
    options: tuple[Option, ...]
    description: T = EMPTY
    hint: Hint | None = None
    warning: T = EMPTY               # drawn as a loud band above the options, whatever they hold


@dataclass(frozen=True)
class Section:
    title: T
    groups: tuple[Group, ...]
    inputs: tuple[str, ...] = ()     # file fields shown as a card after the groups (unused by the Qt GUI: the
    #                                  game files are chosen on its Install page)


@dataclass(frozen=True)
class Area:
    """First row of tabs (quests / equipment); its sections are the second row. `master` is a bool switch shown
    above the tabs; with it off, every option of the area is disabled."""
    title: T
    sections: tuple[Section, ...]
    master: Option | None = None


STAT_CHOICES = (
    Choice(StatMode.KEEP, T("No cambiar", "Don't change"),
           T("Se conserva el valor del juego original.", "The original game's value is kept.")),
    Choice(StatMode.PERCENT, T("Progresivo", "Progressive"),
           T("Cambio de hasta un 20 %, casi siempre pequeño, así que el equipo sigue mejorando al avanzar. "
             "Un valor 0 sigue siendo 0.",
             "A change of up to 20%, usually small, so gear still improves as you progress. A value of 0 stays 0.")),
    Choice(StatMode.RANGE, T("Aleatorio", "Random"),
           T("Cualquier valor entre el mínimo y el máximo de ese tipo de equipo en el mismo rango (bajo, alto o G) "
             "del juego original.",
             "Any value between the minimum and maximum of that kind of equipment in the same rank (low, high "
             "or G) of the original game.")),
)
STAT_MODES_HELP = T(
    "Progresivo: cambio de hasta un 20 %, casi siempre pequeño, así que el equipo sigue mejorando al avanzar. "
    "Aleatorio: cualquier valor entre el mínimo y el máximo de ese tipo de equipo en el mismo rango (bajo, alto "
    "o G) del juego original.",
    "Progressive: a change of up to 20%, usually small, so gear still improves as you progress. Random: any value "
    "between the minimum and maximum of that kind of equipment in the same rank (low, high or G) of the original "
    "game.")


def stat(field: str, label: T, requires: str, tooltip: T = EMPTY) -> Option:
    return Option(field, label, tooltip, choices=STAT_CHOICES, requires=requires, compact=True)
