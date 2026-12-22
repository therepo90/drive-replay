import asyncio

import pytest
from websockets.asyncio.client import connect
from websockets.asyncio.server import serve

from drive_replay.camera import CAMERAS
from drive_replay.gen import drive_pb2 as pb
from drive_replay.protocol import MAX_WINDOW_MS, answer
from drive_replay.scenario import DURATION_MS, Kind, RoadUser, ego_at, frame_times
from drive_replay.server import handle

FRONT, LEFT, RIGHT = CAMERAS


def car(x: float, y: float) -> RoadUser:
    return RoadUser(1, Kind.CAR, x, y, 4.5, 1.85, 1.5)


def request(start_ms: int, end_ms: int) -> bytes:
    return pb.ClientMessage(frames=pb.FrameRequest(request_id=7, start_ms=start_ms, end_ms=end_ms)).SerializeToString()


def test_car_straight_ahead_is_in_the_middle_of_the_front_camera():
    box = FRONT.detect(car(20, 0))
    assert box.left + box.width / 2 == pytest.approx(0.5, abs=0.01)


def test_nearer_car_has_a_bigger_box():
    assert FRONT.detect(car(10, 0)).width > FRONT.detect(car(40, 0)).width


def test_car_on_the_left_is_seen_only_by_the_left_camera():
    beside = car(1, 4)
    assert LEFT.detect(beside) and not RIGHT.detect(beside)


def test_car_behind_is_not_detected_in_front():
    assert FRONT.detect(car(-15, 0)) is None


def test_car_hidden_behind_a_nearer_one_is_not_detected():
    near, far = car(10, 0), RoadUser(2, Kind.CAR, 60, 0, 4.5, 1.85, 1.5)
    assert [user.id for user, _ in FRONT.detect_all([far, near])] == [1]


def test_brake_is_pressed_during_the_hard_braking_event():
    assert ego_at(15_000).brake_percent > 50
    assert ego_at(5_000).brake_percent == 0


def test_frame_times_stay_inside_the_drive():
    assert list(frame_times(120, 210)) == [150, 200]
    assert list(frame_times(DURATION_MS - 100, DURATION_MS + 500)) == [DURATION_MS - 100, DURATION_MS - 50]


def test_answer_returns_the_requested_window():
    batch = answer(request(1_000, 2_000)).batch
    assert batch.request_id == 7
    assert [batch.frames[0].time_ms, batch.frames[-1].time_ms, len(batch.frames)] == [1_000, 1_950, 20]


@pytest.mark.parametrize("data", [b"", b"\xff\xff", request(0, MAX_WINDOW_MS + 1), request(500, 500)])
def test_bad_request_gets_an_error(data: bytes):
    assert answer(data).WhichOneof("payload") == "error"


def test_server_sends_the_session_and_then_frames():
    async def scenario() -> tuple[pb.ServerMessage, pb.ServerMessage]:
        async with serve(handle, "127.0.0.1", 0) as server:
            port = server.sockets[0].getsockname()[1]
            async with connect(f"ws://127.0.0.1:{port}") as client:
                first = pb.ServerMessage.FromString(await client.recv())
                await client.send(request(0, 500))
                return first, pb.ServerMessage.FromString(await client.recv())

    session, frames = asyncio.run(scenario())
    assert session.session.duration_ms == DURATION_MS
    assert len(frames.batch.frames) == 10
