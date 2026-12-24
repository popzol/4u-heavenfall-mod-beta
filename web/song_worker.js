// Makes one song outside the page, which stops this worker once it has the answer or the player cancels: that also gives
// the song's memory back.
//   in:   {kernel: song.wasm's address, settings, samples, channels, mode}
//   out:  {result: song_kernel.js makeSong's}, or {error}
import { makeSong } from "./song_kernel.js";

self.onmessage = async ({ data }) => {
  try {
    const answer = await fetch(data.kernel);
    if (!answer.ok) throw new Error(`${data.kernel}: ${answer.status}`);
    const module = await WebAssembly.compile(await answer.arrayBuffer());
    const result = makeSong(module, data.settings, data.samples, data.channels, data.mode);
    self.postMessage({ result }, result.ok ? [result.bytes.buffer] : []);
  } catch (error) {
    self.postMessage({ error: String(error?.message ?? error) });
  }
};
