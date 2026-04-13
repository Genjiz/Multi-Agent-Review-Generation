"""Freeze run.yaml into an immutable manifest for reproducibility."""

from __future__ import annotations

import argparse
from pathlib import Path

from review_pipeline.config import load_run_config
from review_pipeline.run_manifest import default_run_manifest_path, write_run_manifest


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Freeze run config into a manifest")
    parser.add_argument(
        "--run-config",
        default="configs/run.yaml",
        help="Path to run.yaml",
    )
    parser.add_argument(
        "--output-manifest",
        default=None,
        help="Path to output manifest.json (default: <run_root>/<run_id>/manifest.json)",
    )
    return parser.parse_args()


def main() -> None:
    args = parse_args()
    config_path = Path(args.run_config).resolve()
    if not config_path.exists():
        raise FileNotFoundError(f"run config not found: {config_path}")

    resolved_config = load_run_config(config_path)
    raw_config = resolved_config["raw"]

    out_path = Path(args.output_manifest).resolve() if args.output_manifest else default_run_manifest_path(
        raw_config,
        config_path,
    )
    manifest = write_run_manifest(
        raw_config=raw_config,
        resolved_config=resolved_config,
        config_path=config_path,
        output_path=out_path,
    )

    print(
        f"Done. output={out_path}, "
        f"config_hash={manifest['hashes']['config_hash'][:12]}..., "
        f"prompt_hash={manifest['hashes']['prompt_hash'][:12]}..."
    )


if __name__ == "__main__":
    main()
