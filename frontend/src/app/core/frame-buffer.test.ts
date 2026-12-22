import assert from 'node:assert/strict';
import { describe, it } from 'node:test';
import { FrameBuffer } from './frame-buffer';

const frames = (from: number, to: number) =>
  Array.from({ length: (to - from) / 50 }, (_, i) => ({ timeMs: from + i * 50 }));

describe('FrameBuffer', () => {
  it('finds the frame shown at a time between two frames', () => {
    const buffer = new FrameBuffer(50, 1000);
    buffer.add(frames(0, 200));
    assert.equal(buffer.at(149)?.timeMs, 100);
    assert.equal(buffer.at(200), undefined);
  });

  it('asks for the first gap, one chunk at a time', () => {
    const buffer = new FrameBuffer(50, 10_000);
    buffer.add(frames(0, 1000));
    assert.deepEqual(buffer.missingWindow(300, 5000, 2000), { startMs: 1000, endMs: 3000 });
  });

  it('asks for nothing when the lookahead is loaded', () => {
    const buffer = new FrameBuffer(50, 10_000);
    buffer.add(frames(0, 3000));
    assert.equal(buffer.missingWindow(0, 2000, 2000), undefined);
  });

  it('never asks past the end of the drive', () => {
    const buffer = new FrameBuffer(50, 1000);
    assert.deepEqual(buffer.missingWindow(900, 5000, 2000), { startMs: 900, endMs: 1000 });
  });
});
