from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Iterable

import oxipng

OPT_LEVEL_MIN = 0
OPT_LEVEL_MAX = 6


def _resolve_inputs(values: Iterable[str]) -> list[str]:
    paths: list[str] = []
    for value in values:
        if any(char in value for char in "*?["):
            matches = [str(path) for path in Path().glob(value)]
            if matches:
                paths.extend(matches)
            else:
                paths.append(value)
        else:
            paths.append(value)
    return paths


def _strip_option(value: str) -> oxipng.StripChunks:
    if value == "none":
        return oxipng.StripChunks.none()
    if value == "safe":
        return oxipng.StripChunks.safe()
    if value == "all":
        return oxipng.StripChunks.all()
    if value.startswith("keep="):
        chunks = [c.encode("ascii") for c in value.split("=", 1)[1].split(",") if c]
        return oxipng.StripChunks.keep(chunks)
    if value.startswith("strip="):
        chunks = [c.encode("ascii") for c in value.split("=", 1)[1].split(",") if c]
        return oxipng.StripChunks.strip(chunks)
    raise argparse.ArgumentTypeError(
        "invalid --strip value, use one of: none|safe|all|keep=NAME,...|strip=NAME,..."
    )


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="oxipng",
        description="Optimize PNG files with pyoxipng",
    )
    parser.add_argument("inputs", nargs="+", help="PNG files or glob patterns")
    parser.add_argument(
        "-o",
        "--opt",
        type=int,
        default=2,
        dest="level",
        help="optimization level (0-6)",
    )
    parser.add_argument("--strip", default="none", type=_strip_option, help="strip chunk mode")
    parser.add_argument(
        "--fix",
        action="store_true",
        dest="fix_errors",
        help="attempt to fix decoding errors",
    )
    parser.add_argument("--force", action="store_true", help="write output even when larger")
    parser.add_argument(
        "--alpha",
        action="store_true",
        dest="optimize_alpha",
        help="optimize alpha channel",
    )
    parser.add_argument(
        "--fast",
        action="store_true",
        dest="fast_evaluation",
        help="enable fast filter evaluation",
    )
    parser.add_argument("--timeout", type=float, default=None, help="timeout in seconds")
    return parser


def main() -> int:
    parser = build_parser()
    args = parser.parse_args()

    if not OPT_LEVEL_MIN <= args.level <= OPT_LEVEL_MAX:
        parser.error("-o/--opt must be in range 0..6")

    inputs = _resolve_inputs(args.inputs)
    if not inputs:
        parser.error("no input files provided")

    failed = False
    for path in inputs:
        if Path(path).is_dir():
            continue
        try:
            oxipng.optimize(
                path,
                level=args.level,
                strip=args.strip,
                fix_errors=args.fix_errors,
                force=args.force,
                optimize_alpha=args.optimize_alpha,
                fast_evaluation=args.fast_evaluation,
                timeout=args.timeout,
            )
        except (TypeError, ValueError, OSError, oxipng.PngError) as exc:
            print(f"oxipng: {path}: {exc}", file=sys.stderr)
            failed = True

    return 1 if failed else 0
