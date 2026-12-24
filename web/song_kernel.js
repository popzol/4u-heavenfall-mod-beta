// A song of the player's, from decoded audio to the file the game plays: the calls of song.wasm. It knows nothing of the
// page: song_worker.js runs it in a browser, and it runs the same way anywhere else.

export const RATE = 48000;      // the rate the page asks the browser to decode at; song.wasm takes it to the game's
export const MODES = { whole: 0, auto: 1 };     // the whole song as the loop; the loop found in it

const REASONS = { 2: "memory", 4: "silent", 5: "long", 6: "short" };     // what song.wasm answers, the player's part
const RESULT_BYTES = 56;        // six whole numbers of 8 bytes and the gain
const FELL_BACK = 5;            // their place: no loop was found, so the whole song is it

// Channels as the browser gives them (Float32Array, 1.0 the full scale) as the samples song.wasm reads: 16 bits, the
// channels interleaved.
export function interleaved(channels) {
  const count = channels.length;
  const samples = new Int16Array(channels[0].length * count);
  channels.forEach((channel, first) => {
    for (let from = 0, to = first; from < channel.length; from += 1, to += count) {
      samples[to] = Math.max(-32768, Math.min(32767, Math.round(channel[from] * 32768)));
    }
  });
  return samples;
}

// `module`: song.wasm compiled. `settings`: the site's songs.json. Returns {ok: true, bytes, fellBack}, or {ok: false,
// reason}: "silent", "long", "short" or "memory". Each song has a memory of its own, let go with it.
export function makeSong(module, settings, samples, channels, mode, rate = RATE) {
  const { memory, malloc, hf_song_room: roomFor, hf_song_make: make, _initialize: initialize } =
    new WebAssembly.Instance(module).exports;
  initialize();
  // Every address is taken as unsigned, and every view made anew: the memory grows with each call
  const place = (bytes) => {
    const at = malloc(bytes) >>> 0;
    if (!at) throw new RangeError("memory");
    return at;
  };
  const write = (values) => {
    const at = place(values.byteLength);
    new values.constructor(memory.buffer, at, values.length).set(values);
    return at;
  };
  const wholes = (at, count) => [...new BigInt64Array(memory.buffer, at, count)].map(Number);
  try {
    const frames = BigInt(samples.length / channels);
    const pcm = write(samples);
    const limits = write(Float64Array.from(settings.limits));
    const tuning = write(Float64Array.from(settings.tuning));
    const result = place(RESULT_BYTES);
    if (roomFor(frames, BigInt(rate), settings.limits[1], result) !== 0) throw new Error("song.wasm: room");
    const [room] = wholes(result, 1);
    const out = place(room);
    const answer = make(pcm, frames, BigInt(rate), BigInt(channels), BigInt(MODES[mode]), 0n, 0n, limits, tuning, out,
                        BigInt(room), result);
    if (REASONS[answer]) return { ok: false, reason: REASONS[answer] };
    if (answer !== 0) throw new Error(`song.wasm: ${answer}`);
    const [size, ...rest] = wholes(result, FELL_BACK + 1);
    return { ok: true, bytes: new Uint8Array(memory.buffer, out, size).slice(), fellBack: rest[FELL_BACK - 1] === 1 };
  } catch (error) {
    if (error instanceof RangeError) return { ok: false, reason: "memory" };
    throw error;
  }
}
