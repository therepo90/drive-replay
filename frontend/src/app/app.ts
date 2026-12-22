import { DecimalPipe } from '@angular/common';
import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { CameraPanel } from './camera-panel/camera-panel';
import { CONNECTION, ReplayStore } from './core/replay-store';
import { SceneView } from './scene-view/scene-view';
import { TelemetryChart } from './telemetry-chart/telemetry-chart';

const RATES = [0.5, 1, 2];
const ARROW_STEP_MS = 1000;

@Component({
  selector: 'app-root',
  imports: [CameraPanel, DecimalPipe, SceneView, TelemetryChart],
  changeDetection: ChangeDetectionStrategy.OnPush,
  templateUrl: './app.html',
  styleUrl: './app.scss',
  host: { '(document:keydown)': 'onKey($event)' },
})
export class App {
  protected readonly store = inject(ReplayStore);
  protected readonly CONNECTION = CONNECTION;
  protected readonly rates = RATES;
  protected readonly activeEvent = computed(() =>
    this.store.session()?.events.find((e) => e.startMs <= this.store.timeMs() && this.store.timeMs() < e.endMs),
  );

  constructor() {
    this.store.start();
  }

  protected seekTo(input: EventTarget | null): void {
    if (input instanceof HTMLInputElement) this.store.seek(input.valueAsNumber);
  }

  protected onKey(event: KeyboardEvent): void {
    // Focused controls keep their own keys: space presses a button, arrows move the slider.
    if (event.target instanceof HTMLButtonElement || event.target instanceof HTMLInputElement) return;
    if (event.key === ' ') this.store.togglePlay();
    else if (event.key === 'ArrowLeft') this.store.seek(this.store.timeMs() - ARROW_STEP_MS);
    else if (event.key === 'ArrowRight') this.store.seek(this.store.timeMs() + ARROW_STEP_MS);
    else return;
    event.preventDefault();
  }
}
