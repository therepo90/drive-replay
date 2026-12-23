"""Compares two detector versions on the same drive.

python -m drive_replay.compare sample DIR                         writes truth, baseline and candidate recordings
python -m drive_replay.compare report TRUTH BASELINE CANDIDATE    prints the scores and where the candidate is worse
"""

import argparse
from pathlib import Path

from .evaluation import MIN_IOU, Evaluation, Score, evaluate, find_regressions
from .gen import drive_pb2 as pb
from .protocol import drive_frames
from .recording import RecordingError, read_recording, write_recording
from .simulated_detector import BASELINE, CANDIDATE, detect

MAX_REGRESSIONS_SHOWN = 5


def write_sample(directory: Path) -> list[Path]:
    directory.mkdir(parents=True, exist_ok=True)
    recordings = {
        "truth": drive_frames(),
        "baseline": detect(drive_frames(), BASELINE),
        "candidate": detect(drive_frames(), CANDIDATE),
    }
    paths = []
    for name, frames in recordings.items():
        path = directory / f"{name}.drive"
        write_recording(path, frames)
        paths.append(path)
    return paths


def report(truth: Path, baseline: Path, candidate: Path, min_iou: float = MIN_IOU) -> str:
    old = evaluate(read_recording(truth), read_recording(baseline), min_iou)
    new = evaluate(read_recording(truth), read_recording(candidate), min_iou)
    lines = [f"{'':<12}{'precision':>18}{'recall':>18}{'mean IoU':>18}"]
    for kind in sorted(old.by_kind.keys() | new.by_kind.keys()):
        name = pb.ObjectKind.Name(kind).removeprefix("OBJECT_KIND_").lower()
        lines.append(_row(name, _score(old, kind), _score(new, kind)))
    lines.append(_row("all", old.total, new.total))
    regressions = find_regressions(old, new)
    lines += ["", f"Candidate is worse in {len(regressions)} places" + (", the biggest:" if regressions else "")]
    for r in regressions[:MAX_REGRESSIONS_SHOWN]:
        lines.append(f"  {r.start_ms / 1000:6.2f} s - {r.end_ms / 1000:6.2f} s   {r.extra_errors} more errors")
    return "\n".join(lines)


def _score(evaluation: Evaluation, kind: int) -> Score:
    return evaluation.by_kind.get(kind, Score())


def _row(name: str, old: Score, new: Score) -> str:
    pairs = ((old.precision, new.precision), (old.recall, new.recall), (old.mean_iou, new.mean_iou))
    return f"{name:<12}" + "".join(f"{_number(a) + ' -> ' + _number(b):>18}" for a, b in pairs)


def _number(value: float | None) -> str:
    return "-" if value is None else f"{value:.3f}"


def main() -> None:
    parser = argparse.ArgumentParser(description="Compares two detector versions on the same drive")
    commands = parser.add_subparsers(dest="command", required=True)
    sample = commands.add_parser("sample", help="write simulated recordings to compare")
    sample.add_argument("directory", type=Path)
    compare = commands.add_parser("report", help="print the comparison")
    for name in ("truth", "baseline", "candidate"):
        compare.add_argument(name, type=Path)
    compare.add_argument("--min-iou", type=float, default=MIN_IOU)
    args = parser.parse_args()
    if args.command == "sample":
        print("\n".join(str(path) for path in write_sample(args.directory)))
        return
    try:
        print(report(args.truth, args.baseline, args.candidate, args.min_iou))
    except (OSError, RecordingError, ValueError) as error:
        parser.exit(1, f"error: {error}\n")


if __name__ == "__main__":
    main()
