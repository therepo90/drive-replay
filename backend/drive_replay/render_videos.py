"""Draws the sample camera videos: python -m drive_replay.render_videos <output folder>  (needs ffmpeg on PATH)"""

import argparse
import subprocess
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

from .camera import CAMERAS, Camera, Point
from .scenario import DURATION_MS, FRAME_INTERVAL_MS, LANE_WIDTH, Kind, RoadUser, distance_at, frame_times, road_users_at

WIDTH, HEIGHT = 960, 540
SCALE = 2  # drawn bigger and scaled down, which smooths the edges
Color = tuple[int, int, int]

SKY_TOP, SKY_BOTTOM = (92, 128, 168), (214, 214, 204)
GRASS, ROAD, SHOULDER, PAINT = (86, 104, 74), (66, 70, 76), (120, 116, 106), (232, 232, 226)
COLORS: dict[int, Color] = {
    1: (176, 48, 44),
    2: (222, 224, 226),
    3: (216, 160, 52),
    4: (40, 76, 132),
    5: (190, 74, 120),
    6: (52, 140, 120),
    7: (90, 80, 160),
}
ROAD_EDGE = LANE_WIDTH * 1.5
FAR = 180.0


class Painter:
    def __init__(self, camera: Camera) -> None:
        self.camera = camera
        self.size = (WIDTH * SCALE, HEIGHT * SCALE)
        self.sky = self._gradient()

    def draw(self, time_ms: int) -> Image.Image:
        self.image = self.sky.copy()
        self.canvas = ImageDraw.Draw(self.image)
        travelled = distance_at(time_ms / 1000)
        self._strip(-400, 400, GRASS)
        self._strip(-ROAD_EDGE - 1.8, ROAD_EDGE + 1.8, SHOULDER)
        self._strip(-ROAD_EDGE, ROAD_EDGE, ROAD)
        for y in (-ROAD_EDGE + 0.2, ROAD_EDGE - 0.2):
            self._strip(y - 0.08, y + 0.08, PAINT)
        x = -(travelled % 9) - 45
        while x < 110:
            for y in (-LANE_WIDTH / 2, LANE_WIDTH / 2):
                self._ground(x, x + 4, y - 0.08, y + 0.08, PAINT)
            x += 9
        boxes = self._scenery(travelled) + [(user, COLORS[user.id]) for user in road_users_at(time_ms)]
        for user, color in sorted(boxes, key=lambda b: -(b[0].x ** 2 + b[0].y ** 2)):
            self._road_user(user, color)
        return self.image.resize((WIDTH, HEIGHT), Image.Resampling.BOX)

    def _scenery(self, travelled: float) -> list[tuple[RoadUser, Color]]:
        """Houses and posts that repeat along the road; only their distance from the car changes."""
        items = []
        for spacing, y, size, color in (
            (34, 17, (12, 9, 6.5), (156, 132, 112)),
            (41, -19, (15, 10, 8), (128, 138, 146)),
            (17, 8.4, (0.2, 0.2, 5), (70, 70, 70)),
            (17, -8.4, (0.2, 0.2, 5), (70, 70, 70)),
        ):
            x = -(travelled % spacing) - 2 * spacing
            while x < 150:
                items.append((RoadUser(0, Kind.CAR, x, y, *size), color))
                x += spacing
        return items

    def _road_user(self, user: RoadUser, color: Color) -> None:
        if user.id and user.kind in (Kind.CAR, Kind.CYCLIST):
            self._box(user, 0.25, user.height * 0.6, 1.0, color)
            self._box(user, user.height * 0.6, user.height, 0.55, (48, 56, 64))
        else:
            self._box(user, 0.0, user.height, 1.0, color)

    def _box(self, user: RoadUser, bottom: float, top: float, part: float, color: Color) -> None:
        x0, x1 = user.x - user.length * part / 2, user.x + user.length * part / 2
        y0, y1 = user.y - user.width / 2, user.y + user.width / 2
        cx, cy, cz = self.camera.position
        # Only the faces turned towards the camera, each with its own shade.
        if x0 > cx:
            self._polygon([(x0, y0, bottom), (x0, y1, bottom), (x0, y1, top), (x0, y0, top)], _shade(color, 0.82))
        if x1 < cx:
            self._polygon([(x1, y0, bottom), (x1, y1, bottom), (x1, y1, top), (x1, y0, top)], _shade(color, 0.9))
        if y0 > cy:
            self._polygon([(x0, y0, bottom), (x1, y0, bottom), (x1, y0, top), (x0, y0, top)], _shade(color, 0.66))
        if y1 < cy:
            self._polygon([(x0, y1, bottom), (x1, y1, bottom), (x1, y1, top), (x0, y1, top)], _shade(color, 0.72))
        if top < cz:
            self._polygon([(x0, y0, top), (x1, y0, top), (x1, y1, top), (x0, y1, top)], _shade(color, 1.08))

    def _strip(self, y0: float, y1: float, color: Color) -> None:
        self._ground(-FAR, FAR * 4, y0, y1, color)

    def _ground(self, x0: float, x1: float, y0: float, y1: float, color: Color) -> None:
        self._polygon([(x0, y0, 0), (x1, y0, 0), (x1, y1, 0), (x0, y1, 0)], color)

    def _polygon(self, points: list[Point], color: Color) -> None:
        pixels = self.camera.project_polygon(points)
        if pixels:
            self.canvas.polygon([(u * self.size[0], v * self.size[1]) for u, v in pixels], fill=color)

    def _gradient(self) -> Image.Image:
        column = Image.new("RGB", (1, 64))
        for y in range(64):
            k = min(1.0, y / 30)
            column.putpixel((0, y), tuple(round(a + (b - a) * k) for a, b in zip(SKY_TOP, SKY_BOTTOM)))
        return column.resize(self.size, Image.Resampling.BILINEAR)


def _shade(color: Color, k: float) -> Color:
    return tuple(min(255, round(c * k)) for c in color)


def render(camera: Camera, folder: Path) -> Path:
    target = folder / f"{camera.id}.mp4"
    command = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{WIDTH}x{HEIGHT}"]
    command += ["-r", str(1000 // FRAME_INTERVAL_MS), "-i", "-", "-c:v", "libx264", "-crf", "27", "-pix_fmt", "yuv420p"]
    # A key frame every half a second keeps seeking fast.
    command += ["-g", "10", "-movflags", "+faststart", str(target)]
    painter = Painter(camera)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ffmpeg:
        for time_ms in frame_times(0, DURATION_MS):
            ffmpeg.stdin.write(painter.draw(time_ms).tobytes())
        ffmpeg.stdin.close()
    if ffmpeg.returncode:
        raise RuntimeError(f"ffmpeg failed for {camera.id}")
    return target


def main() -> None:
    parser = argparse.ArgumentParser(description="Draws the sample camera videos")
    parser.add_argument("folder", type=Path)
    folder: Path = parser.parse_args().folder
    folder.mkdir(parents=True, exist_ok=True)
    with ProcessPoolExecutor(len(CAMERAS)) as pool:
        for path in pool.map(render, CAMERAS, [folder] * len(CAMERAS)):
            print(path)


if __name__ == "__main__":
    main()
