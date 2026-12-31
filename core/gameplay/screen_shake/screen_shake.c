/* Screen Shake at No (gameplay/screen_shake/screen_shake.py): the shakes drawn in the
 * game's camera clips go as the clips play. The engine's own shakes never start then: mod_options_stub.s's
 * gate_shake_request refuses them.
 *
 * A camera clip (of an rCameraList, "LCM") is three tracks of keys, the eye, the point it looks at and its turn, and a
 * field of view; a frame is a sixtieth of a second. Two functions of the game play one:
 *   - FUN_00c03d70, a frame of an event camera of sMhCamera (a quest's: a mount, a pin, a roar, a kill). Its call of
 *     FUN_00c00e0c, which steps the clip's clock once the four values are written, comes to screen_shake_event;
 *   - FUN_0032f3f8, uMotionCamera's update (the story's and the towns' scenes). Its call of FUN_00ae9bd8 for the field
 *     of view, the last value it asks, comes to screen_shake_scene.
 * Both write the values again, each the average of its track over the frames around the one shown, by a window that
 * reaches as far before it as after it: what goes back and forth is gone, and the camera's way is neither late nor
 * early. Past the clip's first or last frame the window goes on with the half turn of what it has inside, so those two
 * frames are the clip's own and the next camera takes over where it did; in a clip that goes round (a pin) it goes
 * round too. A cut inside a clip ends the window as its ends do: one shot's frames never mix with the other's. Nothing
 * of the game's reading of the tracks changes.
 *
 * Build: tools/build/build_code_space.py (arm-none-eabi-gcc, screen_shake.ld); the game's
 * functions are named in blocks.py GAME_SYMBOLS.
 */

typedef unsigned int u32;
typedef unsigned char u8;

#define ENGINE_VFP __attribute__((pcs("aapcs-vfp")))    /* the game passes and returns floats in s0-s3 */

#define SIDE_MAX 16                 /* screen_shake.py SIDE_MAX: the most frames the window has on each side */

/* A clip: its frames; its tracks start at + 0x1C */
#define CLIP_FRAMES 0x10            /* u32 */
#define CLIP_TRACKS 0x1C

/* An event camera of sMhCamera (0xD8 bytes) */
#define EVENT_EYE 0x00              /* float[3], as the next three */
#define EVENT_AIM 0x10
#define EVENT_UP 0x20
#define EVENT_FOV 0x34              /* float */
#define EVENT_TRACKS 0x40           /* struct track_state[4]: eye, aim, turn, field of view */
#define EVENT_CLOCK 0x90            /* float: the frame shown (what FUN_00c00e0c steps) */
#define CLOCK_FLAGS 0x10            /* u8, in the clock */
#define CLOCK_GOES_ROUND 1          /* past the clip's last frame it goes on from the first, the same one */

/* uMotionCamera */
#define SCENE_EYE 0x40              /* float[3], as the next two */
#define SCENE_UP 0x50
#define SCENE_AIM 0x60
#define SCENE_TRACKS 0x130          /* struct track_state[4], in the same order */

enum { EYE, AIM, TURN, FOV };       /* the tracks' order in both */

typedef struct { float x, y, z, w; } vec4;

struct track_state {                /* where the game's reader of a track is */
    const u8 *track;
    float time;                     /* its key's frame */
    const u8 *key;
    u32 size;
};

struct screen_shake_data {          /* screen_shake.py data_block */
    int side;                       /* the window's frames on each side of the one shown, 1 to SIDE_MAX */
    float cut;                      /* a step of the eye longer than this (squared), in one frame... */
    float alone;                    /* ... and than each step beside it this many times (squared) is a cut */
    float weights[SIDE_MAX + 1];    /* by the distance from the frame shown; both sides add up to 1 */
};

_Static_assert(sizeof(struct screen_shake_data) == DATA_SIZE, "blocks.py SCREEN_SHAKE_DATA_SIZE");

struct window {                     /* the frames averaged, from the one shown, and what each weighs */
    float round;                    /* the frames of a clip that goes round, 0 in the others */
    int first, last;                /* -SIDE_MAX to 0, 0 to SIDE_MAX */
    float weights[2 * SIDE_MAX + 1];    /* of first to last; the frame shown is number SIDE_MAX */
};

extern const struct screen_shake_data screen_shake_data;

ENGINE_VFP vec4 track_sample(struct track_state *state, float frame);           /* FUN_00aea788 */
ENGINE_VFP float track_sample_number(struct track_state *state, float frame);   /* FUN_00ae9bd8 */
void camera_timer_step(u8 *camera, u8 *clock);                                  /* FUN_00c00e0c */

#define F32(p, off) (*(float *)((p) + (off)))

/* The clip's frame `k` places from `frame` */
static float frame_at(const struct window *w, float frame, int k)
{
    frame += (float)k;
    if (w->round > 0.0f) {
        while (frame < 0.0f)
            frame += w->round;
        while (frame > w->round)
            frame -= w->round;
    }
    return frame;
}

/* The frames of the clip from w->first to w->last, cut short where the eye's step stands alone */
static void stop_at_cuts(struct window *w, const struct track_state *eye, float frame)
{
    const struct screen_shake_data *data = &screen_shake_data;
    struct track_state state = *eye;
    float steps[2 * SIDE_MAX + 2];  /* steps[i]: from frame first + i - 1 to first + i, squared; 0 at both ends */
    int i, first = w->first, count = w->last - first;
    vec4 before = track_sample(&state, frame_at(w, frame, first));

    steps[0] = 0.0f;
    for (i = 1; i <= count; i++) {
        vec4 now = track_sample(&state, frame_at(w, frame, first + i));
        float x = now.x - before.x, y = now.y - before.y, z = now.z - before.z;

        steps[i] = x * x + y * y + z * z;
        before = now;
    }
    steps[count + 1] = 0.0f;
    for (i = 1; i <= count; i++) {
        if (steps[i] <= data->cut || steps[i] <= data->alone * steps[i - 1] || steps[i] <= data->alone * steps[i + 1])
            continue;
        if (first + i > 0) {
            w->last = first + i - 1;
            return;
        }
        w->first = first + i;
    }
}

/* The window's part past `edge`, its last frame on the side `way` (1 or -1), given to the frames inside: a frame past
 * the edge stands for the edge's value twice less that of the frame as far inside (`far`, its last frame there, if none
 * is) */
static void fold(struct window *w, int edge, int far, int way)
{
    const struct screen_shake_data *data = &screen_shake_data;
    float *weights = &w->weights[SIDE_MAX];
    int out;

    for (out = edge + way; out * way <= data->side; out += way) {
        float weight = data->weights[out * way];
        int in = 2 * edge - out;

        weights[edge] += 2.0f * weight;
        weights[(in - far) * way < 0 ? far : in] -= weight;
    }
}

static void make_window(struct window *w, const struct track_state *eye, float frame, int goes_round)
{
    const struct screen_shake_data *data = &screen_shake_data;
    float end = (float)(*(const u32 *)(eye->track - CLIP_TRACKS + CLIP_FRAMES) - 1);
    int side = data->side, k;

    w->round = goes_round ? end : 0.0f;
    w->first = w->round == 0.0f && frame < (float)side ? -(int)frame : -side;
    w->last = w->round == 0.0f && end - frame < (float)side ? (int)(end - frame) : side;
    stop_at_cuts(w, eye, frame);
    for (k = w->first; k <= w->last; k++)
        w->weights[SIDE_MAX + k] = data->weights[k < 0 ? -k : k];
    fold(w, w->last, w->first, 1);
    fold(w, w->first, w->last, -1);
}

/* A track's average over the window. A turn (a quaternion) means the same with its sign changed: each frame's takes the
 * sign of the one shown */
static vec4 average(const struct track_state *track, float frame, const struct window *w, int turn)
{
    struct track_state state = *track;      /* the game's own reader stays where it is */
    vec4 shown = track_sample(&state, frame), sum = {0.0f, 0.0f, 0.0f, 0.0f};
    int k;

    for (k = w->first; k <= w->last; k++) {
        vec4 now = track_sample(&state, frame_at(w, frame, k));
        float weight = w->weights[SIDE_MAX + k];

        if (turn && now.x * shown.x + now.y * shown.y + now.z * shown.z + now.w * shown.w < 0.0f)
            weight = -weight;
        sum.x += weight * now.x;
        sum.y += weight * now.y;
        sum.z += weight * now.z;
        sum.w += weight * now.w;
    }
    return sum;
}

/* The clip's values at `frame` without its shake: eye, aim and up written, the field of view returned */
static float steady(const struct track_state *tracks, float frame, int goes_round, float *eye, float *aim, float *up)
{
    struct window w;
    struct track_state state = tracks[FOV];
    float size, fov = 0.0f;
    vec4 now;
    int k;

    make_window(&w, &tracks[EYE], frame, goes_round);
    now = average(&tracks[EYE], frame, &w, 0);
    eye[0] = now.x;
    eye[1] = now.y;
    eye[2] = now.z;
    now = average(&tracks[AIM], frame, &w, 0);
    aim[0] = now.x;
    aim[1] = now.y;
    aim[2] = now.z;
    now = average(&tracks[TURN], frame, &w, 1);
    size = now.x * now.x + now.y * now.y + now.z * now.z + now.w * now.w;
    if (size > 0.0f) {              /* the turn's second row, as the game makes it of a quaternion of size 1 */
        size = 2.0f / size;
        up[0] = (now.x * now.y - now.z * now.w) * size;
        up[1] = 1.0f - (now.x * now.x + now.z * now.z) * size;
        up[2] = (now.y * now.z + now.x * now.w) * size;
    }
    for (k = w.first; k <= w.last; k++)
        fov += w.weights[SIDE_MAX + k] * track_sample_number(&state, frame_at(&w, frame, k));
    return fov;
}

/* FUN_00c03d70's call of FUN_00c00e0c(camera, clock), the clock an event camera's + EVENT_CLOCK */
__attribute__((used, section(".text.entry"))) void screen_shake_event(u8 *camera, u8 *clock)
{
    u8 *event = clock - EVENT_CLOCK;
    const struct track_state *tracks = (const struct track_state *)(event + EVENT_TRACKS);

    F32(event, EVENT_FOV) = steady(tracks, F32(clock, 0), clock[CLOCK_FLAGS] & CLOCK_GOES_ROUND,
                                   &F32(event, EVENT_EYE), &F32(event, EVENT_AIM), &F32(event, EVENT_UP));
    camera_timer_step(camera, clock);
}

/* FUN_0032f3f8's call of FUN_00ae9bd8(state, frame), the state uMotionCamera's fourth */
__attribute__((used)) ENGINE_VFP float screen_shake_scene(struct track_state *fov, float frame)
{
    struct track_state *tracks = fov - FOV;
    u8 *camera = (u8 *)tracks - SCENE_TRACKS;

    track_sample_number(fov, frame);        /* the game's own reader goes on, as in the call this one replaces */
    return steady(tracks, frame, 0, &F32(camera, SCENE_EYE), &F32(camera, SCENE_AIM), &F32(camera, SCENE_UP));
}
