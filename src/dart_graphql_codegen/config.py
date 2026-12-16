#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Loads the ``[tool.dart-graphql-codegen]`` table, the equivalent of ``[tool.ariadne-codegen]``."""

import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

TABLE = "dart-graphql-codegen"


@dataclass(frozen=True)
class Config:
    root: Path
    """Directory the config file lives in; relative paths resolve against it."""
    target_path: Path
    base_import: str
    remote_schema_url: str | None = None
    schema_path: Path | None = None
    headers: dict[str, str] = field(default_factory=dict)
    scalars: dict[str, str] = field(default_factory=dict)
    license_header: str | None = None
    format: bool = True
    reserved_type_names: tuple[str, ...] = ()
    all_fields_max_depth: int | None = None
    """Default ``maxDepth`` of the generated ``allFields``; ``None`` for no limit."""
    """Names declared next to the generated code (e.g. the client class) that schema types must not take."""


def load_config(path: Path, **overrides: Any) -> Config:
    path = path.resolve()
    with path.open("rb") as f:
        document = tomllib.load(f)

    try:
        table = document["tool"][TABLE]
    except KeyError:
        raise ValueError(f"{path} has no [tool.{TABLE}] table") from None

    table = {**table, **{k: v for k, v in overrides.items() if v is not None}}
    root = path.parent

    def resolve(value: str | Path) -> Path:
        value = Path(value)
        return value if value.is_absolute() else root / value

    if not table.get("remote_schema_url") and not table.get("schema_path"):
        raise ValueError("Set either remote_schema_url or schema_path")

    return Config(
        root=root,
        target_path=resolve(table["target_path"]),
        base_import=table["base_import"].rstrip("/"),
        remote_schema_url=table.get("remote_schema_url") if not table.get("schema_path") else None,
        schema_path=resolve(table["schema_path"]) if table.get("schema_path") else None,
        headers=dict(table.get("headers", {})),
        scalars=dict(table.get("scalars", {})),
        license_header=table.get("license_header"),
        format=table.get("format", True),
        reserved_type_names=tuple(table.get("reserved_type_names", ())),
        all_fields_max_depth=table.get("all_fields_max_depth"),
    )
