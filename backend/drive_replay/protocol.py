"""Turns the scenario into Protocol Buffers messages."""

from collections.abc import Iterator

from .camera import CAMERAS
from .gen import drive_pb2 as pb
from .scenario import DURATION_MS, EVENTS, FRAME_INTERVAL_MS, EventKind, Kind, ego_at, frame_times, road_users_at

MAX_WINDOW_MS = 5_000
MPS_TO_KPH = 3.6

OBJECT_KINDS = {
    Kind.CAR: pb.OBJECT_KIND_CAR,
    Kind.TRUCK: pb.OBJECT_KIND_TRUCK,
    Kind.PEDESTRIAN: pb.OBJECT_KIND_PEDESTRIAN,
    Kind.CYCLIST: pb.OBJECT_KIND_CYCLIST,
}
EVENT_KINDS = {
    EventKind.CUT_IN: pb.EVENT_KIND_CUT_IN,
    EventKind.HARD_BRAKING: pb.EVENT_KIND_HARD_BRAKING,
    EventKind.PEDESTRIAN: pb.EVENT_KIND_PEDESTRIAN,
}


def session_message() -> pb.ServerMessage:
    session = pb.SessionInfo(
        id="sample-drive",
        title="Sample drive (simulated)",
        duration_ms=DURATION_MS,
        frame_interval_ms=FRAME_INTERVAL_MS,
        cameras=[pb.CameraInfo(id=c.id, label=c.label, video_url=f"sample/{c.id}.mp4") for c in CAMERAS],
        events=[
            pb.DriveEvent(kind=EVENT_KINDS[e.kind], label=e.label, start_ms=e.start_ms, end_ms=e.end_ms) for e in EVENTS
        ],
    )
    for time_ms in frame_times(0, DURATION_MS):
        ego = ego_at(time_ms)
        session.telemetry.time_ms.append(time_ms)
        session.telemetry.speed_kph.append(ego.speed * MPS_TO_KPH)
        session.telemetry.acceleration.append(ego.acceleration)
        session.telemetry.brake_percent.append(ego.brake_percent)
    return pb.ServerMessage(session=session)


def answer(data: bytes) -> pb.ServerMessage:
    """Answers one client message; a bad request gets an Error message, not an exception."""
    message = pb.ClientMessage()
    try:
        message.ParseFromString(data)
    except Exception:  # the exception's type depends on the protobuf runtime (upb, C++ or pure Python)
        return _error(0, "not a ClientMessage")
    if message.WhichOneof("payload") != "frames":
        return _error(0, "empty message")
    request = message.frames
    if not 0 < request.end_ms - request.start_ms <= MAX_WINDOW_MS:
        return _error(request.request_id, f"a window has to be between 1 and {MAX_WINDOW_MS} ms long")
    frames = [_frame(time_ms) for time_ms in frame_times(request.start_ms, request.end_ms)]
    return pb.ServerMessage(batch=pb.FrameBatch(request_id=request.request_id, frames=frames))


def drive_frames() -> Iterator[pb.Frame]:
    """Every frame of the drive, with the true boxes."""
    return (_frame(time_ms) for time_ms in frame_times(0, DURATION_MS))


def _frame(time_ms: int) -> pb.Frame:
    ego = ego_at(time_ms)
    users = road_users_at(time_ms)
    frame = pb.Frame(
        time_ms=time_ms,
        ego=pb.EgoState(
            speed_kph=ego.speed * MPS_TO_KPH,
            acceleration=ego.acceleration,
            brake_percent=ego.brake_percent,
            distance_m=ego.distance,
        ),
        objects=[
            pb.TrackedObject(
                id=u.id, kind=OBJECT_KINDS[u.kind], x=u.x, y=u.y, length=u.length, width=u.width, height=u.height
            )
            for u in users
        ],
    )
    for camera in CAMERAS:
        detections = frame.cameras.add(camera_id=camera.id).detections
        for user, box in camera.detect_all(users):
            detections.add(
                object_id=user.id,
                kind=OBJECT_KINDS[user.kind],
                confidence=0.98 - 0.003 * abs(user.x),
                left=box.left,
                top=box.top,
                width=box.width,
                height=box.height,
            )
    return frame


def _error(request_id: int, text: str) -> pb.ServerMessage:
    return pb.ServerMessage(error=pb.Error(request_id=request_id, message=text))
