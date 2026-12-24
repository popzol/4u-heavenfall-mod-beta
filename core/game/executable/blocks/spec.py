"""Core block and variable specifications and scene helpers."""

from dataclasses import dataclass

@dataclass(frozen=True)
class BlockSpec:
    """Code (`source`: a path under core/; .s assembled, .c compiled and linked with the .ld of the
    same name) or data (`size` bytes, zero in the layout, written by the patcher with Layout.place).
    `region`: "auto" (any code region, the first where it fits) or the name of one.
    `thumb`: compile a .c source as Thumb (about 35 % smaller); its entry and float code stay ARM and
    game functions are called with long_call.
    `units`: more C sources (paths under core/) compiled one by one and linked into the block with its
    source, each keeping its own static names.
    `defines`: C macros (`NAME=value`) the source is compiled with, for the values a patcher's Python owns.
    `values`: a data block whose format holds only numbers (ids, counts, prices, colours), never an address: the pack
    check (packs.check) does not read its words as pointer slots (B135, "the second place").
    `scene`: when the block's code runs or its data is read (no
    default, the build refuses a block without one): RESIDENT (in the executable; `resident` says why), QUEST, TOWN,
    SCREEN + a screen's name, PORT (the ported monsters' machinery) or a ported monster's key (his pack). The blocks
    of a scene in PACKED_SCENES are its pack, out of the executable and loaded only when the scene needs them
    ("As built: code manager step 2", "step 3"); their region
    is that pack's (`region` stays "auto"). QUEST stays in the executable (no quest pack), and so does a screen of no
    pack's slot.
    `read_in`: a pack's block that words of the game (a patched game word: a table's pointer) name: the scenes those
    words' readers run in, each of which its pack must cover (pack_covers); the build's check refuses such a word
    without it.
    `entries`: the labels of a pack's code block that blocks outside the pack may name: the build makes a resident
    stub for each (block ENTRY_STUBS) and links the name to it. "label" falls back to returning 0 while the pack is
    out; "label=symbol" to the game function GAME_SYMBOLS names, or to a resident code block's global label (a gate's
    "off": the game's own call).
    `opens`: those of `entries` that open a screen (a screen pack's, SCREEN + a name): their stub loads the pack first
    when it is out (pack_loader.c pack_open)."""
    name: str
    feature: str
    source: str | None = None
    size: int = 0
    align: int = 4
    region: str = "auto"
    thumb: bool = False
    units: tuple[str, ...] = ()
    defines: tuple[str, ...] = ()
    values: bool = False
    scene: str | None = None
    resident: str = ""
    read_in: tuple[str, ...] = ()
    entries: tuple[str, ...] = ()
    opens: tuple[str, ...] = ()

    @property
    def pack(self) -> str | None:
        """The pack the block is built into (a name of PACK_SLOTS), or None: in the executable."""
        from core.game.executable.blocks.pack_slots import PACK_SLOTS
        return self.scene if self.scene in PACK_SLOTS else None


@dataclass(frozen=True)
class VariableSpec:
    """Memory in .bss, zero when the game starts. `debug` variables are only used by diagnostic builds:
    they go after the others and may overlap each other. `scene`: RESIDENT, or a pack's scene (BlockSpec.scene), whose
    loader zeroes the variable each time it loads the pack (it stays in .bss: read while the pack is out, it is 0)."""
    name: str
    feature: str
    size: int
    align: int = 4
    debug: bool = False
    region: str = "bss_tail"
    gap: bool = False       # placed first, in the gap its region's first aligned variable leaves (it must fit)
    scene: str = "resident"


# The scenes (BlockSpec.scene)
RESIDENT = "resident"       # in the executable, every scene: BlockSpec.resident says why
QUEST = "quest"             # a quest's: stays in the executable (no quest pack)
TOWN = "town"               # the town's (aVillage, aEvent, aArena): the town's pack, loaded as a town area starts
SCREEN = "screen:"          # + the screen's name: a screen's own pack, loaded as the screen opens (PACK_SLOTS)
PORT = "port"               # the ported monsters' machinery, loaded with their packs
DIAGNOSTIC = "a diagnostic build's only, never a player's"      # the reason a probe's or a test's block gives
DIAGNOSTIC_SCENE = {"scene": RESIDENT, "resident": DIAGNOSTIC}  # BlockSpec(..., **DIAGNOSTIC_SCENE)


def scene_error(spec: BlockSpec) -> str | None:
    """What is wrong with `spec`'s scene declaration and what to write instead, or None."""
    scene = spec.scene
    if scene is None:
        return (f"{spec.name}: no scene. Write scene=RESIDENT with resident=\"<why>\", QUEST, TOWN, "
                f"SCREEN + \"<screen>\", PORT or a ported monster's key (docs/develop/code_space.md, \"The block's "
                "scene\")")
    if not is_scene(scene):
        return (f"{spec.name}: scene {scene!r} is none of RESIDENT, QUEST, TOWN, SCREEN + a name, PORT or a "
                "monster's key")
    if scene == RESIDENT and not spec.resident.strip():
        return f"{spec.name}: a resident block says why: resident=\"<what runs it in every scene>\""
    if scene != RESIDENT and spec.resident:
        return f"{spec.name}: resident=\"...\" is for scene=RESIDENT only (its scene is {scene!r})"
    if spec.read_in and spec.pack is None:
        return (f"{spec.name}: read_in is for a pack's block, and the block is in the executable (scene {scene!r}): "
                "leave it out")
    for other in spec.read_in:
        if not is_scene(other) or other == RESIDENT:
            return f"{spec.name}: read_in names {other!r}, which is no scene"
        if other not in pack_covers(spec.pack):
            return (f"{spec.name}: read_in names {other!r}, which pack {spec.pack} does not cover (it is loaded in "
                    f"{', '.join(sorted(pack_covers(spec.pack)))}): the game reads those words while the pack may be "
                    "out; keep the block resident")
    if spec.entries and spec.pack is None:
        return (f"{spec.name}: entries are a pack's labels, and the block is in the executable (scene {scene!r}): "
                "leave them out")
    if spec.entries and not spec.source:
        return f"{spec.name}: entries are labels of a code block"
    for entry in spec.entries:
        label, _, fallback = entry.partition("=")
        if not label or "=" in fallback or (_ and not fallback):
            return f"{spec.name}: entry {entry!r} is \"label\" or \"label=game_symbol\""
    labels = {entry.partition("=")[0] for entry in spec.entries}
    for label in spec.opens:
        if label not in labels:
            return f"{spec.name}: opens names {label!r}, which is none of its entries"
        if not scene.startswith(SCREEN):
            return f"{spec.name}: opens is for a screen's pack (SCREEN + a name), and its scene is {scene!r}"
    return None


def is_scene(scene: str) -> bool:
    """Whether `scene` is one BlockSpec.scene may name."""
    from core.game.executable.blocks.pack_slots import PACK_SLOTS
    return scene in (RESIDENT, QUEST, TOWN, PORT) or scene in PACK_SLOTS or \
        scene.startswith(SCREEN) and len(scene) > len(SCREEN)


def pack_side(pack: str) -> str:
    """"town" for the town's and the screens' packs, "quest" for a quest's (the port machinery and the ported
    monsters'): the two sides are never loaded together, so no reference crosses between them."""
    return "town" if pack == TOWN or pack.startswith(SCREEN) else "quest"


def pack_covers(pack: str) -> frozenset[str]:
    """The scenes pack `pack` is loaded in: a quest's packs (the machinery and the ported monsters') from the quest's
    load to the scene gate, the town's in the town, a screen's while it is open."""
    return frozenset((pack,)) if pack_side(pack) == "town" else frozenset((QUEST, PORT, pack))
