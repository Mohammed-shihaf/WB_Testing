"""CLI entry to materialise JSON Schemas for CI registries / contract testing."""

from __future__ import annotations

import argparse
from pathlib import Path

from whitebox_lab.config.settings import Settings

from whitebox_lab.schemas.catalog import export_schemas


def main() -> int:
    parser = argparse.ArgumentParser(description="Emit JSON Schemas + catalog.json")

    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="Destination directory (default: <schema_export_base>/schemas/json)",
    )

    args = parser.parse_args()

    settings = Settings()

    base = Path(settings.schema_export_base).resolve()

    destination = args.output_dir or (base / "schemas" / "json")

    written = export_schemas(destination)

    print(f"Wrote {len(written)} schema artifact(s) under {destination}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
