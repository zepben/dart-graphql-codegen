#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Generate Dart GraphQL query builders from a schema, as configured by [tool.dart-graphql-codegen]."""

import argparse
import logging
import shutil
import subprocess
from pathlib import Path

from dart_graphql_codegen.config import Config, load_config
from dart_graphql_codegen.package import generate_package
from dart_graphql_codegen.schema import load_schema

log = logging.getLogger("dart_graphql_codegen")


def generate(config: Config) -> list[Path]:
    files = generate_package(load_schema(config), config)

    target = config.target_path
    target.mkdir(parents=True, exist_ok=True)
    for stale in target.glob("*.dart"):
        stale.unlink()

    written = []
    for name, content in files.items():
        path = target / name
        path.write_text(content)
        written.append(path)
    log.info("Wrote %d files to %s", len(written), target)

    if config.format:
        _dart_format(target, config.root)
    return written


def _dart_format(target: Path, cwd: Path) -> None:
    dart = shutil.which("dart")
    if dart is None:
        log.warning("dart is not on PATH; generated code was not formatted")
        return
    subprocess.run([dart, "format", "--output=write", str(target)], cwd=cwd, check=True)


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(prog="dart-graphql-codegen", description=__doc__)
    parser.add_argument("--config", type=Path, default=Path("codegen.toml"), help="TOML file with [tool.dart-graphql-codegen]")
    parser.add_argument("--schema-path", help="Read the schema from an SDL or introspection JSON file instead")
    parser.add_argument("--remote-schema-url", help="Override remote_schema_url")
    parser.add_argument("--target-path", help="Override target_path")
    args = parser.parse_args(argv)

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    config = load_config(
        args.config,
        schema_path=args.schema_path,
        remote_schema_url=args.remote_schema_url,
        target_path=args.target_path,
    )
    generate(config)
