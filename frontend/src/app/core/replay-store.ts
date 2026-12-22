import { computed, DestroyRef, inject, Injectable, signal } from '@angular/core';
import { create, fromBinary, toBinary } from '@bufbuild/protobuf';
import { ClientMessageSchema, Frame, ServerMessageSchema, SessionInfo } from '../gen/drive_pb';
import { FrameBuffer } from './frame-buffer';

const SERVER_URL = 'ws://127.0.0.1:8765';
const RECONNECT_MS = 2000;
const LOOKAHEAD_MS = 6000;
const CHUNK_MS = 2000;

export const CONNECTION = { CONNECTING: 'connecting', ONLINE: 'online', OFFLINE: 'offline' } as const;
export type Connection = (typeof CONNECTION)[keyof typeof CONNECTION];

/**
 * The single clock of the application. Videos, detections, the 3D view and the charts all follow `timeMs`;
 * the clock stops when the frame it needs has not arrived yet.
 */
@Injectable({ providedIn: 'root' })
export class ReplayStore {
  readonly connection = signal<Connection>(CONNECTION.CONNECTING);
  readonly session = signal<SessionInfo | undefined>(undefined);
  readonly timeMs = signal(0);
  readonly playing = signal(false);
  readonly buffering = signal(false);
  readonly rate = signal(1);
  readonly receivedBytes = signal(0);
  readonly frame = computed<Frame | undefined>(() => {
    this.revision();
    return this.buffer?.at(this.timeMs());
  });

  private readonly revision = signal(0);
  private buffer?: FrameBuffer<Frame>;
  private socket?: WebSocket;
  private reconnectTimer?: ReturnType<typeof setTimeout>;
  private nextRequestId = 1;
  private pending = false;
  private lastTick = 0;
  private animation = 0;

  constructor() {
    inject(DestroyRef).onDestroy(() => {
      cancelAnimationFrame(this.animation);
      clearTimeout(this.reconnectTimer);
      if (this.socket) this.socket.onclose = null;
      this.socket?.close();
    });
  }

  start(): void {
    this.connect();
    this.animation = requestAnimationFrame((now) => this.tick(now));
  }

  togglePlay(): void {
    if (!this.session()) return;
    if (!this.playing() && this.timeMs() >= this.lastFrameMs()) this.seek(0);
    this.playing.update((playing) => !playing);
  }

  seek(timeMs: number): void {
    this.timeMs.set(Math.min(Math.max(0, timeMs), this.lastFrameMs()));
    this.requestAhead();
  }

  private lastFrameMs(): number {
    const session = this.session();
    return session ? session.durationMs - session.frameIntervalMs : 0;
  }

  private tick(now: number): void {
    const elapsed = Math.min(now - this.lastTick, 100); // a tab in the background does not jump ahead
    this.lastTick = now;
    if (this.playing()) this.advance(elapsed * this.rate());
    this.animation = requestAnimationFrame((next) => this.tick(next));
  }

  private advance(byMs: number): void {
    const next = Math.min(this.timeMs() + byMs, this.lastFrameMs());
    const loaded = this.buffer?.at(next) !== undefined;
    this.buffering.set(!loaded);
    if (loaded) {
      this.timeMs.set(next);
      if (next >= this.lastFrameMs()) this.playing.set(false);
    }
    this.requestAhead();
  }

  private connect(): void {
    this.connection.set(CONNECTION.CONNECTING);
    const socket = new WebSocket(SERVER_URL);
    socket.binaryType = 'arraybuffer';
    socket.onmessage = (event: MessageEvent<ArrayBuffer>) => this.receive(event.data);
    socket.onclose = () => {
      this.connection.set(CONNECTION.OFFLINE);
      this.pending = false;
      this.reconnectTimer = setTimeout(() => this.connect(), RECONNECT_MS);
    };
    this.socket = socket;
  }

  private receive(data: ArrayBuffer): void {
    this.receivedBytes.update((bytes) => bytes + data.byteLength);
    const { payload } = fromBinary(ServerMessageSchema, new Uint8Array(data));
    switch (payload.case) {
      case 'session':
        this.connection.set(CONNECTION.ONLINE);
        // After a reconnect the frames received earlier are still valid.
        this.buffer ??= new FrameBuffer<Frame>(payload.value.frameIntervalMs, payload.value.durationMs);
        this.session.set(payload.value);
        break;
      case 'batch':
        this.pending = false;
        this.buffer?.add(payload.value.frames);
        this.revision.update((revision) => revision + 1);
        break;
      case 'error':
        this.pending = false;
        console.error('Server refused a request:', payload.value.message);
        return;
    }
    this.requestAhead();
  }

  private requestAhead(): void {
    if (this.pending || this.socket?.readyState !== WebSocket.OPEN) return;
    const window = this.buffer?.missingWindow(this.timeMs(), LOOKAHEAD_MS, CHUNK_MS);
    if (!window) return;
    this.pending = true;
    const message = create(ClientMessageSchema, {
      payload: { case: 'frames', value: { requestId: this.nextRequestId++, ...window } },
    });
    this.socket.send(toBinary(ClientMessageSchema, message));
  }
}
