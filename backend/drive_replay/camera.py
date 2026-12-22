"""Pinhole cameras on the ego car. The sample videos and the detections use the same projection, so the boxes fit."""

from dataclasses import dataclass
from math import cos, radians, sin, tan

from .scenario import RoadUser

NEAR = 0.4
ASPECT = 16 / 9
MAX_DETECTION_DISTANCE = 95.0
MIN_BOX_SIZE = 0.008

Point = tuple[float, float, float]
Pixel = tuple[float, float]

BOX_EDGES = ((0, 1), (1, 3), (3, 2), (2, 0), (4, 5), (5, 7), (7, 6), (6, 4), (0, 4), (1, 5), (2, 6), (3, 7))


@dataclass(frozen=True)
class Box:
    left: float
    top: float
    width: float
    height: float

    def contains(self, other: "Box") -> bool:
        return (
            self.left <= other.left
            and self.top <= other.top
            and self.left + self.width >= other.left + other.width
            and self.top + self.height >= other.top + other.height
        )


@dataclass(frozen=True)
class Camera:
    id: str
    label: str
    yaw_degrees: float  # to the left
    fov_degrees: float = 80.0
    position: Point = (1.2, 0.0, 1.5)

    def to_camera(self, point: Point) -> Point:
        """Ego frame -> camera frame (depth, left, up)."""
        dx, dy, dz = (point[i] - self.position[i] for i in range(3))
        yaw = radians(self.yaw_degrees)
        return dx * cos(yaw) + dy * sin(yaw), -dx * sin(yaw) + dy * cos(yaw), dz

    def to_image(self, point: Point) -> Pixel:
        """Camera frame -> image, 0..1 in both directions; the depth has to be at least NEAR."""
        depth, left, up = point
        focal = 0.5 / tan(radians(self.fov_degrees) / 2)
        return 0.5 - focal * left / depth, 0.46 - focal * ASPECT * up / depth

    def project_polygon(self, points: list[Point]) -> list[Pixel]:
        """Projects a polygon, cutting off what is behind the camera."""
        source = [self.to_camera(p) for p in points]
        clipped: list[Point] = []
        for a, b in zip(source, source[1:] + source[:1]):
            if a[0] >= NEAR:
                clipped.append(a)
            if (a[0] >= NEAR) != (b[0] >= NEAR):
                clipped.append(_cut(a, b))
        return [self.to_image(p) for p in clipped] if len(clipped) >= 3 else []

    def detect_all(self, users: list[RoadUser]) -> list[tuple[RoadUser, Box]]:
        """Detections from the nearest one; a road user fully behind a nearer one is not seen."""
        found: list[tuple[RoadUser, Box]] = []
        for user in sorted(users, key=lambda u: u.x**2 + u.y**2):
            box = self.detect(user)
            if box and not any(nearer.contains(box) for _, nearer in found):
                found.append((user, box))
        return found

    def detect(self, user: RoadUser) -> Box | None:
        """The visible part of the road user's box in the image, or None when the camera does not see it."""
        if (user.x**2 + user.y**2) ** 0.5 > MAX_DETECTION_DISTANCE:
            return None
        corners = [self.to_camera(c) for c in corners_of(user)]
        pixels = [self.to_image(c) for c in corners if c[0] >= NEAR]
        for i, j in BOX_EDGES:
            if (corners[i][0] >= NEAR) != (corners[j][0] >= NEAR):
                pixels.append(self.to_image(_cut(corners[i], corners[j])))
        if not pixels:
            return None
        left, right = (_clamp(f(p[0] for p in pixels)) for f in (min, max))
        top, bottom = (_clamp(f(p[1] for p in pixels)) for f in (min, max))
        if right - left < MIN_BOX_SIZE or bottom - top < MIN_BOX_SIZE:
            return None
        return Box(left, top, right - left, bottom - top)


def corners_of(user: RoadUser) -> list[Point]:
    return [
        (user.x + sx * user.length / 2, user.y + sy * user.width / 2, z)
        for sx in (-1, 1)
        for sy in (-1, 1)
        for z in (0.0, user.height)
    ]


def _cut(a: Point, b: Point) -> Point:
    k = (NEAR - a[0]) / (b[0] - a[0])
    return NEAR, a[1] + (b[1] - a[1]) * k, a[2] + (b[2] - a[2]) * k


def _clamp(value: float) -> float:
    return min(1.0, max(0.0, value))


CAMERAS = (
    Camera("front", "Front", 0.0),
    Camera("left", "Left", 65.0),
    Camera("right", "Right", -65.0),
)
