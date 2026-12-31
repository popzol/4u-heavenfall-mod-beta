"""Install the hunter Smithy's recipe runs with or without the ported gear."""

from core.game.executable.code_space import BASE_ADDRESS, CodeSpaceError, Layout

GATE_VISIBLE = 1        # listed whatever the hunter has obtained
GATE_OBTAINED = 2       # listed once the first material has been obtained at least once (new items: item_obtained)
HOOK = 0x2F210C         # FUN_002f210c(ctx, kind, index): a create recipe by index; its `cmp r1, #0` is hooked
HOOK_FIRST = bytes.fromhex("000051e3")
WALK = 0xA382B8         # FUN_00a38268's `add r0, r4, r4, lsl #1` and `add r6, r7, r0, lsl #3`: the record of index r4
WALK_FIRST = bytes.fromhex("840084e0") + bytes.fromhex("806187e0")
WALK_SECOND = bytes.fromhex("0060a0e1")                      # mov r6, r0


def supports_new_recipes(code: bytes | bytearray) -> bool:
    """True if the recipe function and the Smithy's walk are as the update's executable has them, unpatched."""
    if len(code) <= WALK - BASE_ADDRESS + 8:
        return False
    return bytes(code[HOOK - BASE_ADDRESS:HOOK - BASE_ADDRESS + 4]) == HOOK_FIRST \
        and bytes(code[WALK - BASE_ADDRESS:WALK - BASE_ADDRESS + 8]) == WALK_FIRST


def install_recipe_hooks(code: bytearray, layout: Layout) -> None:
    """Install the two readers once, whether the first runs are ports or imports from the other game."""
    if not supports_new_recipes(code):
        raise CodeSpaceError("unexpected Smithy recipe readers")
    layout.place(code, "new_recipes")
    layout.hook(code, HOOK, "new_recipes", original=HOOK_FIRST, link=False)
    layout.hook(code, WALK, layout.symbol("new_recipes", "recipe_walk"), original=WALK_FIRST[:4])
    if bytes(code[WALK - BASE_ADDRESS + 4:WALK - BASE_ADDRESS + 8]) != WALK_FIRST[4:]:
        raise CodeSpaceError(f"unexpected instruction at {WALK + 4:#x}")
    code[WALK - BASE_ADDRESS + 4:WALK - BASE_ADDRESS + 8] = WALK_SECOND
