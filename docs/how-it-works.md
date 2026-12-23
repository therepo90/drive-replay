# How it works

## The path of one frame

1. `scenario.py` knows where every road user is at any millisecond. Positions are keyframes with smooth interpolation, so the drive is
   the same every time.
2. `camera.py` projects each road user's 3D box into the three cameras and gets 2D boxes.
3. `protocol.py` packs the ego state, objects and boxes into a `Frame` message.
4. `server.py` sends frames over WebSocket when the client asks for a window of time.
5. `ReplayStore` decodes them into `FrameBuffer`. Its `frame` signal is the frame for the current time, and every view reads it.

## One clock

Three videos, boxes, a 3D scene and charts have to show the same moment. If each played by itself they would drift apart, so
`ReplayStore.timeMs` is the only clock. It moves in `requestAnimationFrame` by the time that has really passed, multiplied by the speed.

A `<video>` element cannot be driven frame by frame without stuttering. `CameraPanel` lets it play and compares its `currentTime` with the
clock: above 120 ms of drift it seeks. When paused, the limit is 10 ms, so the picture matches the boxes. The target is the middle of a frame, because at its
exact start rounding could show the previous one. The sample videos have a key frame every 0.5 s, which keeps seeking fast.

The videos are downloaded whole before they play. A browser seeks in a remote file with HTTP range requests, and Tauri's built-in file server does not
answer them: every jump would start from zero. Long recordings would need a local server with ranges instead.

## Buffering

The client asks for 2 s windows until the next 6 s are loaded, one request at a time. After a jump on the timeline the first missing window is
simply the one at the new position. When a frame has not arrived, the clock stops and the videos pause with it: late data slows playback
down but never shows boxes from another moment.

The telemetry of the whole drive comes once, in `SessionInfo`, as one array per signal. Arrays of numbers are packed in Protocol
Buffers, so they take less space than a message per sample, and the charts need them in that shape anyway.

## Camera projection

A pinhole camera in three steps:

1. Move the point so that the camera is at the origin, and rotate it by the camera's yaw. Now we have depth, left and up.
2. Divide by depth: `u = 0.5 - f * left / depth`. Things twice as far look half as big.
3. `f = 0.5 / tan(fov / 2)` makes the field of view fill the picture.

Points behind the camera break the division, so polygons and boxes are first cut at a plane 0.4 m in front of it. The videos are drawn with the same
functions, which is why the boxes fit exactly.

A road user whose box lies fully inside a nearer one is treated as hidden. That is a simplification: a box is bigger than the
vehicle in it.

## Comparing detectors

`evaluation.py` scores a detector against the true boxes, camera by camera and frame by frame:

1. Detections choose a true box of the same kind in the order of their confidence, taking the one with the highest IoU (common area divided by joined area).
2. With an IoU of at least 0.5 the pair is a true positive. Any other detection is a false positive; a true box left without a pair is a false negative.
3. Precision is the share of detections that were right, recall the share of objects that were found. They are kept per object kind, because many
   easy cars would hide missed pedestrians.

`find_regressions` subtracts the errors of the two versions in every frame and joins worse frames at most 200 ms apart, so an engineer gets a list of
moments to look at instead of single frames.

A recording (`recording.py`) is a file of `Frame` messages, each preceded by its length. Protocol Buffers messages do not mark their own end; with the
length a long drive can be read one frame at a time.

## Coordinates

The ego frame has x forward and y left (as in ISO 8855). Three.js looks along -z with x to the right, so `SceneView` places an object at
`(-y, height / 2, -x)`.

## Questions worth being able to answer

- Why does the client ask for windows instead of the server pushing frames at 20 Hz? (Pausing, seeking and 2× need no server state.)
- What happens when a field is added to the schema? (Old clients skip unknown field numbers; numbers must never be reused.)
- What limits this with a one-hour drive? (`FrameBuffer` never evicts; the telemetry would need to be downsampled.)
- Why are the 3D view and the charts behind `@defer`? (They are the heaviest bundles, and the page appears without them.)
- What would real recordings change? (Every camera and sensor has its own timestamps, so frames are matched by the nearest time.)
