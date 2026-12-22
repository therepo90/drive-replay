import { afterNextRender, ChangeDetectionStrategy, Component, DestroyRef, effect, ElementRef, inject, viewChild } from '@angular/core';
import * as THREE from 'three';
import { OrbitControls } from 'three/examples/jsm/controls/OrbitControls.js';
import { OBJECT_STYLES } from '../core/object-style';
import { ReplayStore } from '../core/replay-store';
import { Frame, TrackedObject } from '../gen/drive_pb';

const LANE_WIDTH = 3.6;
const DASH_SPACING = 9;
const DASH_COUNT = 24;
const EGO_COLOR = '#f2f6f8';

/** The surroundings of the car in 3D. Ego frame (x forward, y left) -> three.js (-z forward, -x left, y up). */
@Component({
  selector: 'app-scene-view',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `<canvas #canvas aria-label="3D view of the road users around the car"></canvas>`,
  styles: `
    :host { position: relative; display: block; overflow: hidden; }
    canvas { position: absolute; inset: 0; width: 100%; height: 100%; }
  `,
})
export class SceneView {
  private readonly store = inject(ReplayStore);
  private readonly host = inject<ElementRef<HTMLElement>>(ElementRef);
  private readonly canvas = viewChild.required<ElementRef<HTMLCanvasElement>>('canvas');

  private readonly scene = new THREE.Scene();
  private readonly camera = new THREE.PerspectiveCamera(48, 1, 0.1, 400);
  private readonly dashes = new THREE.Group();
  private readonly objects = new Map<number, THREE.Mesh>();
  private renderer?: THREE.WebGLRenderer;

  constructor() {
    const destroyRef = inject(DestroyRef);
    this.build();
    effect(() => {
      const frame = this.store.frame();
      if (frame) this.update(frame);
    });
    afterNextRender(() => {
      this.renderer = new THREE.WebGLRenderer({ canvas: this.canvas().nativeElement, antialias: true });
      this.renderer.setPixelRatio(devicePixelRatio);
      const controls = new OrbitControls(this.camera, this.canvas().nativeElement);
      controls.target.set(0, 0, -12);
      controls.maxPolarAngle = Math.PI / 2.1;
      controls.addEventListener('change', () => this.render());
      const resize = new ResizeObserver(() => this.resize());
      resize.observe(this.host.nativeElement);
      controls.update();
      destroyRef.onDestroy(() => {
        resize.disconnect();
        controls.dispose();
        this.renderer?.dispose();
      });
    });
  }

  private build(): void {
    this.scene.background = new THREE.Color('#10171d');
    this.scene.fog = new THREE.Fog('#10171d', 60, 130);
    this.scene.add(new THREE.HemisphereLight('#dfefff', '#26313a', 2.4));
    const sun = new THREE.DirectionalLight('#ffffff', 1.6);
    sun.position.set(-20, 40, 15);
    this.scene.add(sun);

    const road = new THREE.Mesh(
      new THREE.PlaneGeometry(LANE_WIDTH * 3, 400),
      new THREE.MeshStandardMaterial({ color: '#25303a' }),
    );
    road.rotation.x = -Math.PI / 2;
    this.scene.add(road);

    const paint = new THREE.MeshBasicMaterial({ color: '#8fa1b0' });
    for (const x of [-1.5, 1.5]) {
      const edge = new THREE.Mesh(new THREE.BoxGeometry(0.14, 0.02, 400), paint);
      edge.position.x = x * LANE_WIDTH;
      this.scene.add(edge);
    }
    const dash = new THREE.BoxGeometry(0.14, 0.02, 4);
    for (let i = 0; i < DASH_COUNT; i++) {
      for (const x of [-0.5, 0.5]) {
        const mesh = new THREE.Mesh(dash, paint);
        mesh.position.set(x * LANE_WIDTH, 0, (6 - i) * DASH_SPACING);
        this.dashes.add(mesh);
      }
    }
    this.scene.add(this.dashes, this.box(4.6, 1.9, 1.5, EGO_COLOR));
    this.camera.position.set(9, 15, 20);
  }

  private update(frame: Frame): void {
    this.dashes.position.z = (frame.ego?.distanceM ?? 0) % DASH_SPACING;
    const present = new Set(frame.objects.map((o) => o.id));
    for (const object of frame.objects) {
      const mesh = this.meshFor(object);
      mesh.visible = true;
      mesh.position.set(-object.y, object.height / 2, -object.x);
    }
    for (const [id, mesh] of this.objects) if (!present.has(id)) mesh.visible = false;
    this.render();
  }

  private meshFor(object: TrackedObject): THREE.Mesh {
    let mesh = this.objects.get(object.id);
    if (!mesh) {
      mesh = this.box(object.length, object.width, object.height, OBJECT_STYLES[object.kind].color);
      this.objects.set(object.id, mesh);
      this.scene.add(mesh);
    }
    return mesh;
  }

  private box(length: number, width: number, height: number, color: string): THREE.Mesh {
    const geometry = new THREE.BoxGeometry(width, height, length);
    const mesh = new THREE.Mesh(geometry, new THREE.MeshStandardMaterial({ color, transparent: true, opacity: 0.82 }));
    mesh.add(new THREE.LineSegments(new THREE.EdgesGeometry(geometry), new THREE.LineBasicMaterial({ color })));
    mesh.position.y = height / 2;
    return mesh;
  }

  private resize(): void {
    const { clientWidth, clientHeight } = this.host.nativeElement;
    if (!clientWidth || !clientHeight) return;
    this.renderer?.setSize(clientWidth, clientHeight, false);
    this.camera.aspect = clientWidth / clientHeight;
    this.camera.updateProjectionMatrix();
    this.render();
  }

  private render(): void {
    this.renderer?.render(this.scene, this.camera);
  }
}
