/* What the parts of the gear on its way to other consoles share: ../new_gear/felyne_wire.c, online.c and
 * online_town.c. */
#ifndef EXCLUSIVES_ONLINE_H
#define EXCLUSIVES_ONLINE_H

#include "../../game/executable/save_layout.h"

typedef unsigned char u8;
typedef unsigned short u16;
typedef unsigned int u32;
#define ARM __attribute__((target("arm")))          /* what the game and the stubs call; the rest is Thumb */
#define GAME __attribute__((long_call))
#define COMES_BACK __asm__ volatile("")             /* no jump from ARM to Thumb: the linker would add a veneer */

/* FUN_002ff22c, the copy that takes any address: the info's references are off a word, where FUN_0010ed68 stops a real
 * 3DS */
GAME void mt_memcpy_any(void *to, const void *from, u32 size);

/* The hall's messages: [0] 0, a byte no game reads, [1] the sender's slot, [2] the type, [3] the kind. A console with the
 * mod says who it is in the [0] of kinds 0, 1, 7 and 8: */
#define SAYS_TURNED 1                       /* the ids in it are the receiver's */
#define SAYS_PIECES 2                       /* its build has the pieces of both games */
#define SAYS_GAME 4                         /* and it says which game it is: */
#define SAYS_MH4G 8
#define PALICO 21                           /* the type of a Palico's weapon; then his body's and his head's */
#define CHANNEL 6                           /* the transport's, of the game's own messages */
#define TYPE_CHAT 0x10                      /* a line of the chat */
#define TYPE_HALL 0x15
#define KIND_ASK 0                          /* a new member asks for our info */
#define KIND_INFO 1                         /* a member's info at + INFO_AT, then his main Palico's compact */
#define KIND_CARD 5                         /* a Guild Card when [4] is 0 (given) or 3 (to the hall) */
#define KIND_GEAR 7                         /* the hunter's gear changed: GEAR_SIZE bytes */
#define KIND_FELYNE 8                       /* the main Palico's gear changed */
#define CARD_AT 0x2C                        /* the Guild Card in its message */
#define CARD_SIZE 0x1200
#define INFO_AT 4                           /* the info: [0] the gender; also the gender's place in a gear message */
#define INFO_SIZE 0x2A8                     /* the whole message */
#define INFO_REFS 0x32                      /* in the info: the weapon's reference, the armor's five, the talisman's */
#define GEAR_REFS 0x1C                      /* in a gear message: the same */
#define GEAR_SIZE 0x118
#define REF_SIZE 0x1C                       /* a reference: [0] the equipment type, [2] the id (u16) */

/* The session S */
#define MEMBERS 4
#define MEMBER_SIZE 0x208
#define OWN_SLOT 0x87B8
#define MEMBER_INFO 0x87F0                  /* S + slot * MEMBER_SIZE + this: the info and the compact, as in KIND_INFO */
#define MEMBER_COMPACT 0x8980
#define MEMBER_PRESENT 0x89F2
#define MEMBER_VALID 0x89F3                 /* the info came; 0 again when he leaves */
extern u8 *session_control;

/* Which members play the other game: a bit per session slot */
struct exclusives_online {
    u8 others;                              /* he plays it */
    u8 told;                                /* and he has been sent our gear in his ids */
    u8 only;                                /* a message to all goes to these alone (0: to all) */
    u8 undressed;                           /* his hunter in the hall wears what his info said before it was turned */
    u8 pieces;                              /* his build has the pieces of both games */
    u8 raw;                                 /* he has been sent, with its tickets in our ids, */
    u16 raw_post;                           /* the post of ours with this key (its low half) */
    u8 known;                               /* his game is known: he said it, or his card did */
    u8 unsure;                              /* he has been sent our gear in the form for an unknown game */
    u8 pad[2];
};
extern struct exclusives_online exclusives_online;

/* The Quest Board: a posted quest from WITH_FILE on goes with its file. The data of a post: [2] the quest (u16), [6] a
 * byte the game sends as 0 and never reads, + POST_FILE the file */
#define WITH_FILE 60000
#define POST_TURNED 6                       /* 1: its tickets are already in the receiver's ids */
#define POST_FILE 8
#define FILE_SIZE 0x2000

/* online.c, for online_town.c, and for ../layered/layered_online.c, which has its own header */
ARM void exclusives_online_loot(u8 *file, u32 other);
void exclusives_online_street(u8 *page);
ARM void exclusives_online_looks_come(u8 *message);

/* online_plain.c: the seven references of a hunter for a console that lacks the pieces of `home` (1 MH4G) */
struct plain_weapon {
    u16 piece;                              /* 0 ends them: id | type << 8 | home << 13 */
    u8 id;                                  /* what is sent instead, */
    u8 skills;                              /* the skill row for affinity and element, */
    u8 value[2];                            /* and its reference's [4] and [5]: element or status, */
    u8 rows[4];                             /* [0xC] to [0xF]: sharpness, affinity, level and what its class has */
};
struct plain_kinsect {
    u8 glaive;                              /* the id of one of the weapons */
    u8 training[3];                         /* what its kinsect's gets: power, stamina and speed */
};
struct plain_armor {
    u8 type : 4;                            /* 0 ends them; | home << 3 */
    u8 paired : 1;                          /* the other game has a real piece at the retail id */
    u8 suit : 1;                            /* MH4G keeps its native Suit under the other gender */
    u8 count : 3;
    u8 twin : 5;                            /* skills of the counterpart */
    u16 first : 10;
    u16 skills : 6;                         /* points where the build has no record of them */
    u16 substitute;                         /* first event piece in a run, zero for a pair */
};
struct plain_skills {
    struct {
        u8 tree;                            /* 0: no more */
        signed char points;
    } of[PLAIN_POINTS];                     /* as in an armor's record; 0 the row of those that give none or have one */
};
struct exclusives_online_plain {            /* online.py plain_table() */
    u8 build;                               /* 1: this build has the pieces of both games */
    u8 trees[PLAIN_TREES + 1];              /* the skill trees that change the others' hunt, the weightiest first */
    struct plain_kinsect kinsects[PLAIN_KINSECTS];
    u8 palico[PLAIN_CATS][3];                /* kind | home << 2, original number, event substitute */
    struct plain_armor armor[PLAIN_ARMOR + 1];
    struct plain_skills skills[PLAIN_SKILLS];
    struct plain_weapon weapons[];
};
extern const struct exclusives_online_plain exclusives_online_plain;
u32 exclusives_online_lacked(const u8 *refs, u32 home);
u32 exclusives_online_pair(u32 type, u32 id);
u32 exclusives_online_substitute(u8 *refs, u32 home, u32 gender, u32 card, u32 unsure);

/* felyne_wire.c */
#define CAT_CHECK 0
#define CAT_RETAIL_U 1
#define CAT_RETAIL_G 2
#define CAT_UNKNOWN 3
#define CAT_SWAP 4
u32 felyne_wire_pairs(u8 *message, u32 kind, u32 mode);
void felyne_wire_take(u8 *message, u32 to_other);
void felyne_wire_put_back(u8 *message);
void felyne_wire_known(u8 *message, u32 kind);

#endif
