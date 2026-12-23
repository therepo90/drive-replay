# Drive Replay

Replays a test drive the way an ADAS engineer wants to see it: three camera videos with detected objects drawn on them,
a 3D view of the surroundings and the car's telemetry, all on one timeline.

![A car cuts in: three cameras, 3D view and charts at the same moment](docs/images/cut-in.png)

**Status: early prototype.** The drive, the videos and the detections are simulated by the code in this repository; there is no
real recording and no object detection model behind them. The desktop version has been
built and checked on Windows only.

## What works

- Three videos that follow one clock, with labelled boxes for cars, trucks, cyclists and pedestrians
- A 3D view of the road users around the car; drag to rotate, scroll to zoom
- Speed, acceleration and brake charts; click a chart to jump to that moment
- Event markers on the timeline, playback at 0.5×, 1× and 2×, keyboard control (space, left and right arrow)
- Comparison of two detector versions on the same drive, in the command line: precision, recall, IoU and the moments where the new one is worse
- Frames streamed in small windows ahead of the playhead; playback waits when data is late and reconnects when the server restarts

| Hard braking | Pedestrian at the roadside |
| --- | --- |
| ![Hard braking](docs/images/hard-braking.png) | ![Pedestrian](docs/images/pedestrian.png) |

## Technologies

| Part | Technology | Used for |
| --- | --- | --- |
| Frontend | Angular 22, TypeScript | components, signals as the single source of time |
| 3D view | Three.js (WebGL) | road, vehicles, camera control |
| Charts | Apache ECharts | telemetry of the whole drive |
| Protocol | Protocol Buffers | one schema, generated code for Python and TypeScript |
| Transport | WebSocket | two-way binary messages |
| Backend | Python 3.11+ | simulation, camera projection, streaming server |
| Sample videos | Pillow, FFmpeg | drawing and encoding the camera pictures |
| Desktop | Tauri 2 (Rust) | the same frontend in a desktop window |
| CI | GitLab CI | tests and builds |

## Run it

Needs Python 3.11 or newer and Node 26. Start the server first, then the page in a second terminal.

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
python -m drive_replay.server
```

```bash
cd frontend
npm ci
npm start                        # http://localhost:4200
```

As a desktop window (needs [Rust and the Tauri prerequisites](https://v2.tauri.app/start/prerequisites/); the server still runs separately):

```bash
cd frontend
npm run tauri dev
```

## Compare two detector versions

```bash
cd backend
python -m drive_replay.compare sample recordings       # writes simulated truth, baseline and candidate
python -m drive_replay.compare report recordings/truth.drive recordings/baseline.drive recordings/candidate.drive
```

```text
                     precision            recall          mean IoU
car             1.000 -> 1.000    0.847 -> 0.815    0.890 -> 0.943
pedestrian      1.000 -> 1.000    0.871 -> 0.770    0.888 -> 0.940
...
Candidate is worse in 27 places, the biggest:
   22.80 s -  24.30 s   17 more errors
```

Both "detectors" are simulated: they spoil the true boxes at random with a fixed seed. The simulated candidate places boxes more precisely but misses more
small objects, which one average score would hide.

## Develop

```bash
cd backend && pip install -e ".[dev]" && python -m pytest       # backend tests
cd frontend && npm test                                         # frontend tests
node scripts/generate-proto.mjs                                 # after a change in proto/drive.proto
cd backend && python -m drive_replay.render_videos ../frontend/public/sample   # after a change in the scenario
```

```text
proto/      the message schema
backend/    scenario, cameras, server, video renderer, detector comparison
frontend/   the Angular app, with the Tauri shell in src-tauri/
docs/       how it works, decisions
```

[How it works](docs/how-it-works.md) explains synchronization, buffering and the camera projection. Decisions:
[Protocol Buffers over WebSocket](docs/adr/0001-protobuf-over-websocket.md), [Tauri instead of Electron](docs/adr/0002-tauri-instead-of-electron.md).

## Planned

- Show recorded drives (`.drive` files) in the page; only the comparison reads them now
- Start the Python server together with the desktop window
- Show the comparison of two detector versions on the timeline
- Read XVIZ logs
