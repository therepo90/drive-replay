import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, effect, ElementRef, inject, signal } from '@angular/core';
import { LineChart } from 'echarts/charts';
import { GridComponent, MarkAreaComponent, MarkLineComponent, TitleComponent } from 'echarts/components';
import { ECharts, init, use } from 'echarts/core';
import { CanvasRenderer } from 'echarts/renderers';
import { ReplayStore } from '../core/replay-store';
import { SessionInfo } from '../gen/drive_pb';

use([LineChart, GridComponent, MarkAreaComponent, MarkLineComponent, TitleComponent, CanvasRenderer]);

const FONT = 'Bahnschrift, "DIN Alternate", "Segoe UI", sans-serif';
const MUTED = '#8fa1b0';

/** Speed, acceleration and brake of the whole drive; a line follows the clock and a click moves it. */
@Component({
  selector: 'app-telemetry-chart',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: '',
  styles: ':host { display: block; cursor: pointer; }',
})
export class TelemetryChart {
  private readonly store = inject(ReplayStore);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly chart = signal<ECharts | undefined>(undefined);

  constructor() {
    const destroyRef = inject(DestroyRef);
    afterNextRender(() => {
      const chart = init(this.host.nativeElement);
      const resize = new ResizeObserver(() => chart.resize());
      resize.observe(this.host.nativeElement);
      chart.getZr().on('click', (event) => {
        const [seconds] = chart.convertFromPixel({ gridIndex: 0 }, [event.offsetX, event.offsetY]);
        this.store.seek(seconds * 1000);
      });
      destroyRef.onDestroy(() => {
        resize.disconnect();
        chart.dispose();
      });
      this.chart.set(chart);
    });
    effect(() => {
      const session = this.store.session();
      if (session) this.chart()?.setOption(this.options(session));
    });
    effect(() => {
      const xAxis = this.store.timeMs() / 1000;
      if (!this.store.session()) return;
      const markLine = { data: [{ xAxis }] };
      this.chart()?.setOption({ series: [{ markLine }, { markLine }, { markLine }] });
    });
  }

  private options(session: SessionInfo) {
    const { telemetry } = session;
    const signals = [
      { name: 'Speed, km/h', values: telemetry?.speedKph ?? [], color: '#3dd6c3' },
      { name: 'Acceleration, m/s²', values: telemetry?.acceleration ?? [], color: '#b78bff' },
      { name: 'Brake, %', values: telemetry?.brakePercent ?? [], color: '#ff5f7e' },
    ];
    const seconds = (telemetry?.timeMs ?? []).map((ms) => ms / 1000);
    const areas = session.events.map((e) => [{ xAxis: e.startMs / 1000 }, { xAxis: e.endMs / 1000 }]);
    const slot = 100 / signals.length;
    return {
      animation: false,
      textStyle: { fontFamily: FONT },
      title: signals.map((s, i) => ({
        text: s.name,
        top: `${i * slot + 1}%`,
        left: 8,
        textStyle: { color: MUTED, fontSize: 12, fontWeight: 'normal', fontFamily: FONT },
      })),
      grid: signals.map((_, i) => ({ left: 44, right: 14, top: `${i * slot + 10}%`, height: `${slot - 17}%` })),
      xAxis: signals.map((_, i) => ({
        type: 'value',
        gridIndex: i,
        min: 0,
        max: session.durationMs / 1000,
        axisLabel: { show: i === signals.length - 1, color: MUTED, formatter: '{value} s' },
        axisLine: { lineStyle: { color: '#2d3a45' } },
        splitLine: { show: false },
      })),
      yAxis: signals.map((_, i) => ({
        type: 'value',
        gridIndex: i,
        splitNumber: 2,
        axisLabel: { color: MUTED },
        splitLine: { lineStyle: { color: '#1f2a33' } },
      })),
      series: signals.map((s, i) => ({
        type: 'line',
        xAxisIndex: i,
        yAxisIndex: i,
        showSymbol: false,
        silent: true,
        lineStyle: { width: 2, color: s.color },
        areaStyle: { color: s.color, opacity: 0.1 },
        data: s.values.map((value, k) => [seconds[k], value]),
        markArea: { silent: true, itemStyle: { color: 'rgba(255, 180, 61, 0.13)' }, data: areas },
        markLine: {
          silent: true,
          symbol: 'none',
          label: { show: false },
          lineStyle: { color: '#f2f6f8', type: 'solid', width: 1.5 },
          data: [{ xAxis: 0 }],
        },
      })),
    };
  }
}
