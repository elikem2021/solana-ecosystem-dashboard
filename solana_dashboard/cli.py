"""Command-line interface: one-shot generation and a refresh loop."""

from __future__ import annotations

import argparse
import time
from pathlib import Path
from typing import Any, Callable, Sequence

from .config import load_config
from .pipeline import run_once

RpcTransport = Callable[[str, str, list[Any], float], Any]
HttpFetcher = Callable[[str, float], Any]


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="solana-dashboard",
        description="Generate a Solana ecosystem report and interactive dashboard.",
    )
    parser.add_argument("--config", help="Path to a JSON config file (optional).")
    parser.add_argument("--output", default="output", help="Output directory (default: output).")
    parser.add_argument(
        "--once",
        action="store_true",
        help="Generate a single report and exit (default).",
    )
    parser.add_argument(
        "--serve",
        action="store_true",
        help="Continuously refresh the report on an interval.",
    )
    parser.add_argument(
        "--interval",
        type=int,
        default=None,
        help="Refresh interval in seconds (overrides config refresh_seconds).",
    )
    return parser


def main(
    argv: Sequence[str] | None = None,
    rpc_transport: RpcTransport | None = None,
    http_fetcher: HttpFetcher | None = None,
) -> int:
    args = build_parser().parse_args(argv)
    config = load_config(args.config)
    output_dir = Path(args.output)
    interval = args.interval or int(config.get("refresh_seconds", 300))

    if args.serve:
        while True:
            run_once(config, output_dir, rpc_transport=rpc_transport, http_fetcher=http_fetcher)
            time.sleep(interval)
    else:
        run_once(config, output_dir, rpc_transport=rpc_transport, http_fetcher=http_fetcher)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
