"""Offline research dose. Invoke python -m local69 from the repository root."""

import os

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ.setdefault(key, "2")

import argparse
import json
from pathlib import Path

import numpy as np

from . import SHA256, load, spheres


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    source = parser.add_mutually_exclusive_group(required=True)
    source.add_argument("--demo", action="store_true", help="Five artificial spheres")
    source.add_argument(
        "--spheres", type=Path, help="JSON array of [x,y,z,radius,rx] rows"
    )
    source.add_argument("--input", type=Path, help="All weighted targets in one NPZ")
    parser.add_argument(
        "--offset",
        nargs=3,
        type=float,
        default=[0.0, 0.0, 0.0],
        metavar=("X", "Y", "Z"),
    )
    parser.add_argument(
        "--out", type=Path, help="New directory for metrics.json and points.npz"
    )
    args = parser.parse_args()
    if args.out is not None and args.out.exists():
        parser.error("Choose a new output directory")
    try:
        if args.demo:
            sim = spheres(
                [
                    [-20, 0, 0, 3, 20],
                    [0, 20, 5, 4, 20],
                    [20, 1, -2, 3.5, 20],
                    [12, -20, 18, 4, 20],
                    [-15, 10, 20, 2.4, 20],
                ]
            )
        elif args.spheres:
            sim = spheres(json.loads(args.spheres.read_text(encoding="utf-8-sig")))
        else:
            sim = load(args.input)
        info = {
            "model": sim.version,
            "sha256": SHA256,
            "research_only": True,
            "domain": "local target samples only",
            "profile_factor": sim.factor,
            "offset_mm": args.offset,
            "targets": sim.summary(args.offset),
        }
        text = json.dumps(info, allow_nan=False, indent=2)
        if args.out is not None:
            points = {}
            for i, (p, w) in enumerate(sim.targets):
                points[f"q{i}"] = p + args.offset
                points[f"w{i}"] = w
                points[f"d{i}"] = sim.values(i, args.offset)
            args.out.mkdir(parents=True, exist_ok=False)
            np.savez_compressed(args.out / "points.npz", rx=sim.rx, **points)
            (args.out / "metrics.json").write_text(text + "\n", encoding="utf8")
        print(text)
    except (ValueError, KeyError, OSError, TypeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    main()
