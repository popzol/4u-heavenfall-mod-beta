/* The Quest Board's record of what a member posted, and ours sent whole to one member: caravan_net.c for one that
lacked its bits, ../../equipment/exclusives/online_town.c for one
 * whose game was not known yet. Included after u8, u16, u32 and GAME (long_call) are defined. */
#ifndef BOARD_RECORD_H
#define BOARD_RECORD_H

/* The Quest Board QB, *(session + SESSION_BOARD) */
#define SESSION_BOARD 0x16C
#define BOARD_CHANNEL 0x0C          /* its channel */
#define BOARD_STREAM 0x20           /* its message buffer (FUN_003423f0's stream): the bytes at + 0x24, */
#define BOARD_BYTES 0x24
#define BOARD_SIZE 0x28             /* their count */
#define BOARD_MEMBER 0x50           /* + m * 16: member m's board identity (u32), */
#define MEMBER_STRIDE 16
#define MEMBER_ANSWERED 5           /* ... + 5: its hello answered (the kind 3 case's once-only flag) */
#define BOARD_RECORD 0x90           /* + m * 0x2028: member m's record: */
#define RECORD_STRIDE 0x2028
#define RECORD_STATE 0x00           /* 0 none, 1 posted, 2 departed */
#define RECORD_KEY 0x04
#define RECORD_LIMIT 0x08
#define RECORD_JOINED 0x09
#define RECORD_READY 0x0A
#define RECORD_SLOTS 0x0B           /* 4 bytes */
#define RECORD_START 0x10           /* u64: when it departed */
#define RECORD_EXTRA 0x18           /* 4 bytes */
#define RECORD_DATA_SIZE 0x1C       /* u16 */
#define RECORD_DATA 0x1E            /* {u16, u16 quest id, u8 hub, ...} */
#define RECORD_QUEST (RECORD_DATA + 2)
#define STATE_NONE 0
#define STATE_POSTED 1
#define STATE_DEPARTED 2

/* The board's kinds that carry a record whole, its data last */
#define KIND_STATE 4                /* a member's record, the answer to a hello */
#define KIND_POST 6
#define FLAGS_RELIABLE 0x10         /* FUN_00bb4a44's flags of the board's kind 4 and of the session's sends */
#define NET_LINK 0x64               /* in the network system: the transport FUN_00bb4a44 sends through */
#define WRITER_WORDS 12             /* FUN_00bb0274's writer: 40 bytes */

extern u8 *net_system;                                                               /* 0x10572DC */
extern u32 board_counters[2];       /* 0xEF3224: the posts' key counter, our departures' count */
GAME void net_send(void *net, const void *buffer, u32 size, u32 dest, u32 flags, u32 channel);   /* FUN_00bb4a44 */
GAME void stream_seek(void *stream, int offset, int whence);                         /* FUN_003423f0 */
GAME void stream_writer(u32 *writer, void *stream);                                  /* FUN_00bb0274 */
GAME void stream_write(u32 *writer, const void *data, u32 size);                     /* FUN_00bb0130 */
GAME void stream_u32(u32 *writer, u32 value);                                        /* FUN_00bb01cc */
GAME void stream_u16(u32 *writer, u32 value);                                        /* FUN_00bb01a4 */
GAME void stream_u64(u32 *writer, unsigned long long value);                         /* FUN_00bb01f4 */
GAME void stream_writer_end(u32 *writer);                                            /* FUN_00bb02b4 */
GAME void board_clock(unsigned long long *now);                                      /* FUN_0064e864 */

/* Our record to `member`, a kind 4 written as the game's kind 3 case writes it (0x236DB8) */
static __attribute__((unused)) void board_send_record(u8 *board, u32 own, u32 member)
{
    u8 *rec = board + BOARD_RECORD + own * RECORD_STRIDE, *net = *(u8 **)(net_system + NET_LINK);
    u32 writer[WRITER_WORDS], size = rec[RECORD_DATA_SIZE] | (u32)rec[RECORD_DATA_SIZE + 1] << 8;
    u8 byte;

    if (net == 0)
        return;
    stream_seek(board + BOARD_STREAM, 0, 0);
    stream_writer(writer, board + BOARD_STREAM);
    byte = KIND_STATE;
    stream_write(writer, &byte, 1);
    stream_u32(writer, *(const u32 *)(board + BOARD_MEMBER + own * MEMBER_STRIDE));
    stream_u32(writer, board_counters[1]);
    byte = rec[RECORD_STATE];
    stream_write(writer, &byte, 1);
    stream_u32(writer, *(const u32 *)(rec + RECORD_KEY));
    if (rec[RECORD_STATE] == STATE_POSTED) {
        stream_write(writer, rec + RECORD_LIMIT, 1);
        stream_write(writer, rec + RECORD_JOINED, 1);
        stream_write(writer, rec + RECORD_READY, 1);
        stream_write(writer, rec + RECORD_SLOTS, 4);
    } else {
        unsigned long long now;

        board_clock(&now);
        stream_u64(writer, now - *(const unsigned long long *)(rec + RECORD_START));
    }
    stream_write(writer, rec + RECORD_EXTRA, 4);
    stream_u16(writer, size);
    stream_write(writer, rec + RECORD_DATA, size);
    net_send(net, *(const u8 *const *)(board + BOARD_BYTES), *(const u32 *)(board + BOARD_SIZE), member,
             FLAGS_RELIABLE, *(const u32 *)(board + BOARD_CHANNEL));
    stream_writer_end(writer);
}

#endif
