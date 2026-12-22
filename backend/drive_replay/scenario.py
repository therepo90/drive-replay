"""A made-up, deterministic drive: the ego car and the road users around it at any moment."""

from bisect import bisect_right
from dataclasses import dataclass
from enum import Enum

DURATION_MS = 30_000
FRAME_INTERVAL_MS = 50
LANE_WIDTH = 3.6
VISIBLE_BEHIND = -40.0
VISIBLE_AHEAD = 120.0
FULL_BRAKE_DECELERATION = 8.0

Track = tuple[tuple[float, float], ...]


class Kind(Enum):
    CAR = "car"
    TRUCK = "truck"
    PEDESTRIAN = "pedestrian"
    CYCLIST = "cyclist"


class EventKind(Enum):
    CUT_IN = "cut_in"
    HARD_BRAKING = "hard_braking"
    PEDESTRIAN = "pedestrian"


@dataclass(frozen=True)
class Ego:
    speed: float  # m/s
    acceleration: float  # m/s^2
    brake_percent: float
    distance: float  # m from the start


@dataclass(frozen=True)
class RoadUser:
    id: int
    kind: Kind
    x: float  # m ahead of the ego car
    y: float  # m to the left
    length: float
    width: float
    height: float


@dataclass(frozen=True)
class DriveEvent:
    kind: EventKind
    label: str
    start_ms: int
    end_ms: int


EVENTS = (
    DriveEvent(EventKind.CUT_IN, "Car cuts in from the left", 8_000, 11_000),
    DriveEvent(EventKind.HARD_BRAKING, "Hard braking", 13_000, 16_500),
    DriveEvent(EventKind.PEDESTRIAN, "Pedestrian at the roadside", 20_000, 22_500),
)

EGO_SPEED: Track = ((0, 22), (9, 25), (13, 25), (16.5, 9), (19, 9), (26, 21), (30, 22))

SIZES = {
    Kind.CAR: (4.5, 1.85, 1.5),
    Kind.TRUCK: (10.0, 2.5, 3.6),
    Kind.PEDESTRIAN: (0.5, 0.6, 1.75),
    Kind.CYCLIST: (1.8, 0.6, 1.8),
}

# Distance ahead of the ego car and lateral offset, as (second, metres) keyframes.
VEHICLES: tuple[tuple[int, Kind, Track, Track], ...] = (
    (1, Kind.CAR, ((0, 45), (9, 60), (13, 62), (16.5, 34), (19, 32), (30, 60)), ((0, 0),)),
    (
        2,
        Kind.CAR,
        ((0, -30), (5, 2), (8, 16), (11, 22), (13, 22), (16.5, 9), (19, 10), (24, 22), (30, 28)),
        ((0, LANE_WIDTH), (8, LANE_WIDTH), (11, 0)),
    ),
    (
        3,
        Kind.TRUCK,
        ((0, 38), (7, 24), (12, 3), (16, -12), (20, -35), (30, -60)),
        ((0, -LANE_WIDTH),),
    ),
    (4, Kind.CAR, ((0, -70), (15, -30), (18, 8), (22, 45), (30, 110)), ((0, LANE_WIDTH),)),
)

# (id, kind, second when the ego car passes it, own speed in m/s, lateral offset)
ROADSIDE: tuple[tuple[int, Kind, float, float, float], ...] = (
    (5, Kind.PEDESTRIAN, 22.0, 0.0, -7.6),
    (6, Kind.CYCLIST, 6.0, 5.0, -7.0),
    (7, Kind.PEDESTRIAN, 27.5, 0.0, 7.8),
)

INTEGRATION_STEP = 0.05


def interpolate(track: Track, t: float) -> float:
    """Smooth value of a keyframe track; constant before the first and after the last keyframe."""
    if t <= track[0][0]:
        return track[0][1]
    if t >= track[-1][0]:
        return track[-1][1]
    i = bisect_right([key for key, _ in track], t)
    (t0, v0), (t1, v1) = track[i - 1], track[i]
    k = (t - t0) / (t1 - t0)
    return v0 + (v1 - v0) * k * k * (3 - 2 * k)


def _integrate_distance() -> list[float]:
    steps = round(DURATION_MS / 1000 / INTEGRATION_STEP)
    distances = [0.0]
    for i in range(steps + 1):
        distances.append(distances[-1] + interpolate(EGO_SPEED, (i + 0.5) * INTEGRATION_STEP) * INTEGRATION_STEP)
    return distances


_DISTANCES = _integrate_distance()


def distance_at(t: float) -> float:
    position = max(0.0, min(t / INTEGRATION_STEP, len(_DISTANCES) - 1.001))
    i = int(position)
    return _DISTANCES[i] + (_DISTANCES[i + 1] - _DISTANCES[i]) * (position - i)


def ego_at(time_ms: int) -> Ego:
    t = time_ms / 1000
    h = 0.05
    acceleration = (interpolate(EGO_SPEED, t + h) - interpolate(EGO_SPEED, t - h)) / (2 * h)
    brake = min(100.0, max(0.0, -acceleration / FULL_BRAKE_DECELERATION * 100))
    return Ego(interpolate(EGO_SPEED, t), acceleration, brake, distance_at(t))


def road_users_at(time_ms: int) -> list[RoadUser]:
    t = time_ms / 1000
    users = [RoadUser(id_, kind, interpolate(x, t), interpolate(y, t), *SIZES[kind]) for id_, kind, x, y in VEHICLES]
    for id_, kind, passed_at, speed, y in ROADSIDE:
        x = distance_at(passed_at) - distance_at(t) + speed * (t - passed_at)
        users.append(RoadUser(id_, kind, x, y, *SIZES[kind]))
    return [user for user in users if VISIBLE_BEHIND <= user.x <= VISIBLE_AHEAD]


def frame_times(start_ms: int, end_ms: int) -> range:
    """Times of the frames in [start, end), limited to the drive."""
    first = -(-max(0, start_ms) // FRAME_INTERVAL_MS) * FRAME_INTERVAL_MS
    return range(first, min(end_ms, DURATION_MS), FRAME_INTERVAL_MS)
