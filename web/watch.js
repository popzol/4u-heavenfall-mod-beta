// Tells slow work from work that has stopped. The worker says each time it advances (a piece of a game file read, a
// file of the mod written, a stage begun, a part of the engine downloaded); work is given up only after a silence no
// device needs, however slow: a slow one makes every silence longer, so the longest one it came back from counts too.
export const LEAST_SILENCE = 5 * 60 * 1000;       // ms; the longest of a healthy build is a few seconds on a PC
export const TIMES_THE_LONGEST = 20;              // and this many times the longest silence that ended in progress
const LONGEST_TICK = 2000;    // ms a tick may count: a device that slept, or a tab the browser paused, was not working

export class Watch {
  constructor() {
    this.longest = 0;
    this.silence = 0;
    this.last = null;         // when it ticked last
  }

  // The work moved on.
  advanced() {
    this.longest = Math.max(this.longest, this.silence);
    this.silence = 0;
  }

  // Nothing is asked of the worker: no silence to count.
  rest() {
    this.silence = 0;
    this.last = null;
  }

  // Called about once a second while something is asked of the worker; `now` in ms. True when the work has stopped.
  tick(now) {
    if (this.last !== null) this.silence += Math.min(now - this.last, LONGEST_TICK);
    this.last = now;
    return this.silence >= Math.max(LEAST_SILENCE, TIMES_THE_LONGEST * this.longest);
  }
}
