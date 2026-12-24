"""How much room the new hunter armor and create recipes have in the executable's extension (blocks.py reads
these; no imports, so that blocks.py can). ."""

# New pieces per armor part. A ported monster brings 3 ranks x 2 hunter styles = 6 pieces per part (Alatreon 3);
# 57 = the eleven monsters' 45 (Deviants 3 each, Nargacuga S and Silverwind 4), Lagiacrus 6 (51) and one more port (6);
# 72 = 57 and the three ports worked on at once (Grimclaw Tigrex 2, two whole species 6 each: 69) with 3 to spare.
ARMOR_ROOM = 72
# New create recipes (24 bytes each) in the armor table (types 1-5) and in the weapons' (types 7-20).
# Armor: 250 of 336 used by main's monsters (Ahtal-Ka's included) and 70 for the three ports. The weapons': 11 were
# left after Grimclaw's; Barioth forges 14 and Shogun Ceanataur 16 (379 = 360 + 19); Malfestio forges the first weapon
# of each rank of his 9 lines (397 = 379 + 18). Recipes are not saved.
ARMOR_RECIPE_ROOM = 336
WEAPON_RECIPE_ROOM = 397
# Runs of consecutive new recipes per table: a run sits in front of one recipe of the game (or at the end).
RECIPE_RUNS = 16

RECIPE_RECORD = 24
ARMOR_RECORD = 40
# Block sizes
ARMOR_RECORDS_BYTES = 5 * ARMOR_ROOM * ARMOR_RECORD
ARMOR_NEW_BYTES = 8 * 8              # per equipment type 0-7: first new id, table base
RUNS_BYTES = (RECIPE_RUNS + 1) * 8   # per table: runs of 8 bytes and one empty
