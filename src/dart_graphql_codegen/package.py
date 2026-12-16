#  Copyright 2026 Zeppelin Bend Pty Ltd
#
#  This Source Code Form is subject to the terms of the Mozilla Public
#  License, v. 2.0. If a copy of the MPL was not distributed with this
#  file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""Turns a schema into the set of generated Dart libraries."""

import logging
from datetime import date

from graphql import GraphQLSchema, is_enum_type, is_input_object_type

from dart_graphql_codegen.config import Config
from dart_graphql_codegen.dart_file import (
    CUSTOM_FIELDS,
    ENUMS,
    INPUT_TYPES,
    MUTATIONS,
    QUERIES,
    TYPING_FIELDS,
    DartFile,
)
from dart_graphql_codegen.generators.custom_fields import (
    builder_name,
    generate_custom_fields,
    generate_typing_fields,
    is_composite,
    typing_name,
)
from dart_graphql_codegen.generators.custom_operations import generate_operations
from dart_graphql_codegen.generators.enums import generate_enums
from dart_graphql_codegen.generators.input_types import generate_input_types
from dart_graphql_codegen.naming import BASE_TYPE_NAMES

log = logging.getLogger(__name__)


def generate_package(schema: GraphQLSchema, config: Config) -> dict[str, str]:
    roots = {t.name for t in (schema.query_type, schema.mutation_type, schema.subscription_type) if t}
    if schema.subscription_type:
        log.warning("Subscriptions are not supported; skipping %s", schema.subscription_type.name)

    named = sorted((t for name, t in schema.type_map.items() if not name.startswith("__")), key=lambda t: t.name)
    enums = [t for t in named if is_enum_type(t)]
    inputs = [t for t in named if is_input_object_type(t)]
    composites = [t for t in named if is_composite(t) and t.name not in roots]

    _check_type_names(
        [t.name for t in enums + inputs] + [n for t in composites for n in (builder_name(t), typing_name(t))],
        BASE_TYPE_NAMES | set(config.reserved_type_names),
    )

    files = {name: DartFile(name, config.scalars) for name in (ENUMS, INPUT_TYPES, TYPING_FIELDS, CUSTOM_FIELDS, QUERIES, MUTATIONS)}
    generate_enums(files[ENUMS], enums)
    generate_input_types(files[INPUT_TYPES], inputs)
    generate_typing_fields(files[TYPING_FIELDS], composites)
    generate_custom_fields(files[CUSTOM_FIELDS], composites, config.all_fields_max_depth)
    generate_operations(files[QUERIES], "Query", schema.query_type)
    generate_operations(files[MUTATIONS], "Mutation", schema.mutation_type)

    header = config.license_header.format(year=date.today().year) if config.license_header else None
    return {name: file.render(header, config.base_import) for name, file in files.items()}


def _check_type_names(names: list[str], reserved: set[str]) -> None:
    clashes = sorted(set(names) & reserved)
    if clashes:
        raise ValueError(f"Schema types clash with reserved Dart type names: {', '.join(clashes)}")
    seen: set[str] = set()
    duplicates = sorted({n for n in names if n in seen or seen.add(n)})
    if duplicates:
        raise ValueError(f"Schema types map to duplicate Dart names: {', '.join(duplicates)}")
