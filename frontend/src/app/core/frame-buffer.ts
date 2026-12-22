export interface TimedFrame {
  timeMs: number;
}

export interface TimeWindow {
  startMs: number;
  endMs: number;
}

/** Frames received so far, found by time. The whole sample drive fits in memory, so nothing is evicted. */
export class FrameBuffer<T extends TimedFrame> {
  private readonly frames = new Map<number, T>();

  constructor(
    private readonly intervalMs: number,
    private readonly durationMs: number,
  ) {}

  add(frames: readonly T[]): void {
    for (const frame of frames) this.frames.set(this.indexOf(frame.timeMs), frame);
  }

  at(timeMs: number): T | undefined {
    return this.frames.get(this.indexOf(timeMs));
  }

  /** The first gap within `lookaheadMs` after `timeMs`, at most `chunkMs` long; undefined when nothing is missing. */
  missingWindow(timeMs: number, lookaheadMs: number, chunkMs: number): TimeWindow | undefined {
    const last = this.indexOf(Math.min(timeMs + lookaheadMs, this.durationMs - 1));
    for (let index = this.indexOf(timeMs); index <= last; index++) {
      if (this.frames.has(index)) continue;
      const startMs = index * this.intervalMs;
      return { startMs, endMs: Math.min(startMs + chunkMs, this.durationMs) };
    }
    return undefined;
  }

  private indexOf(timeMs: number): number {
    return Math.floor(timeMs / this.intervalMs);
  }
}
