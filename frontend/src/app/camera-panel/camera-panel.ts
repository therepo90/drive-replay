import { ChangeDetectionStrategy, Component, computed, effect, ElementRef, inject, input, signal, viewChild } from '@angular/core';
import { OBJECT_STYLES } from '../core/object-style';
import { ReplayStore } from '../core/replay-store';
import { CameraInfo } from '../gen/drive_pb';

const PLAYING_DRIFT_S = 0.12;
const PAUSED_DRIFT_S = 0.01;

@Component({
  selector: 'app-camera-panel',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <video #video [attr.src]="source()" [muted]="true" playsinline preload="auto" (loadedmetadata)="sync()"></video>
    @for (box of boxes(); track box.id) {
      <div
        class="box"
        [style.left.%]="box.left"
        [style.top.%]="box.top"
        [style.width.%]="box.width"
        [style.height.%]="box.height"
        [style.color]="box.color"
      >
        @if (box.width > 5) {
          <span [class.inside]="box.top < 5">{{ box.label }} {{ box.confidence }}%</span>
        }
      </div>
    }
    <h2>{{ camera().label }}</h2>
  `,
  styleUrl: './camera-panel.scss',
})
export class CameraPanel {
  readonly camera = input.required<CameraInfo>();

  private readonly store = inject(ReplayStore);
  private readonly video = viewChild.required<ElementRef<HTMLVideoElement>>('video');

  protected readonly source = signal<string | undefined>(undefined);

  protected readonly boxes = computed(() => {
    const seen = this.store.frame()?.cameras.find((c) => c.cameraId === this.camera().id);
    return (seen?.detections ?? []).map((d) => ({
      id: d.objectId,
      left: d.left * 100,
      top: d.top * 100,
      width: d.width * 100,
      height: d.height * 100,
      confidence: Math.round(d.confidence * 100),
      ...OBJECT_STYLES[d.kind],
    }));
  });

  constructor() {
    effect((onCleanup) => {
      const loading = new AbortController();
      let objectUrl: string | undefined;
      onCleanup(() => {
        loading.abort();
        if (objectUrl) URL.revokeObjectURL(objectUrl);
      });
      this.load(this.camera().videoUrl, loading.signal)
        .then((video) => this.source.set((objectUrl = URL.createObjectURL(video))))
        .catch((error: unknown) => {
          if (!loading.signal.aborted) console.error('Video not loaded:', error);
        });
    });
    effect(() => this.sync());
  }

  protected sync(): void {
    this.follow(this.store.timeMs(), this.store.playing() && !this.store.buffering(), this.store.rate());
  }

  /** Loaded whole, because Tauri does not serve parts of a file (HTTP ranges) and seeking needs them. */
  private async load(url: string, signal: AbortSignal): Promise<Blob> {
    const response = await fetch(url, { signal });
    if (!response.ok) throw new Error(`${url}: HTTP ${response.status}`);
    return response.blob();
  }

  /** The video plays by itself and is corrected only when it drifts away from the shared clock. */
  private follow(timeMs: number, running: boolean, rate: number): void {
    const video = this.video().nativeElement;
    const interval = this.store.session()?.frameIntervalMs ?? 0;
    // The middle of the frame, so that rounding never shows the previous one.
    const target = (Math.floor(timeMs / interval) * interval + interval / 2) / 1000;
    video.playbackRate = rate;
    if (Math.abs(video.currentTime - target) > (running ? PLAYING_DRIFT_S : PAUSED_DRIFT_S)) video.currentTime = target;
    if (running && video.paused) video.play().catch(() => undefined); // interrupted by a pause or a seek
    if (!running && !video.paused) video.pause();
  }
}
